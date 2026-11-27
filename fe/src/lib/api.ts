
import { assertCurrentSession, isCurrentSession, sessionGeneration } from './sessionScope';
import type { AgentIdentity } from './agentIdentity';
import { AUTH_STORAGE_KEY, readStoredSession, writeStoredTokens, tokenSubject, isTerminalAuthError, TOKENS_REFRESHED_EVENT } from './authSessionStorage';
import { isNotebookAssistantSaved, notebookAssistantRequest, notebookAssistantTurnComplete, parseNotebookAssistantHistory, type NotebookAssistantHistory, type NotebookAssistantRequest, type NotebookAssistantSaved } from './notebookAssistant';
import type { NoteEditOperation, NoteProposal, NoteThread } from './notebookEdits';
import type { ExecutionSummary, ExecutionPage, ExecutionSurface } from './executionDiagnostics';
export type { NotebookAssistantMessage, NotebookAssistantHistory, NotebookAssistantRequest, NotebookAssistantSaved } from './notebookAssistant';

// Backend API configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';

// ============================================================================
// Types for new API endpoints
// ============================================================================

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
  expiresIn: number;
}

export interface User {
  id: string;
  email: string;
  name: string;
  role: 'admin' | 'user';
  isActive?: boolean;
  createdAt: string;
  updatedAt?: string;
  lastLogin?: string;
  emailVerifiedAt?: string;
  createdBy?: string;
  googleId?: string;
  avatarUrl?: string;
}

export interface AdminUser extends User {
  workspaceCount: number;
  conversationCount: number;
}

export interface AdminUserListResponse {
  users: AdminUser[];
  total: number;
  limit: number;
  offset: number;
  activeCount: number;
  adminCount: number;
  inactiveCount: number;
}

export interface AdminWorkspace {
  id: string;
  name: string;
  ownerId: string;
  ownerEmail: string;
  memberRole: 'OWNER' | 'EDITOR' | 'VIEWER';
  memberCount: number;
  documentCount: number;
  readyDocumentCount: number;
  processingDocumentCount: number;
  conversationCount: number;
  memoryCount: number;
  artifactCount: number;
  createdAt: string;
}

export interface AppNotification {
  id: string;
  recipientUserId: string;
  senderUserId?: string;
  title: string;
  message: string;
  type: string;
  severity: 'info' | 'success' | 'warning' | 'error';
  actionUrl?: string;
  isRead: boolean;
  readAt?: string;
  createdAt: string;
}

export interface NotificationListResponse {
  items: AppNotification[];
  total: number;
  unreadCount: number;
  limit: number;
  offset: number;
}

export interface RecentAccountActivityItem {
  id: string;
  type: 'last_login' | 'workspace_joined' | 'notification_received' | 'document_added' | 'quiz_created' | 'flashcards_created' | 'message_sent';
  occurredAt: string;
  title?: string;
  detail?: string;
}

export interface Workspace {
  id: string;
  name: string;
  description?: string;
  ownerId: string;
  answerPolicy: 'strict' | 'balanced' | 'open';
  confidenceThreshold: number;
  allowFunctionCalling: boolean;
  createdAt: string;
  updatedAt: string;
  memberCount?: number;
}

export interface WorkspaceMember {
  userId: string;
  email: string;
  name: string;
  role: 'OWNER' | 'EDITOR' | 'VIEWER';
  joinedAt: string;
}

export interface WorkspaceOverview {
  documentCount: number;
  readyDocumentCount: number;
  processingDocumentCount: number;
  conversationCount: number;
  memoryCount: number;
  artifactCount: number;
  memberCount: number;
}

export interface Document {
  id: string;
  workspaceId: string;
  name: string;
  originalName: string;
  mimeType: string;
  size: number;
  status: 'NEW' | 'UPLOADING' | 'INDEXING' | 'READY' | 'READY_BASIC' | 'READY_ENRICHED' | 'FAILED' | 'DELETED' | 'ARCHIVED' | 'CANCELED' | 'pending' | 'processing' | 'indexed' | 'error';
  version: number;
  createdAt: string;
  updatedAt: string;
  indexedAt?: string;
  chunkCount?: number;
  categoryId?: string;
  // Processing progress (0-100) for background processing UI
  processingProgress?: number;
  indexCapabilities?: Record<string, {
    status: string;
    modelName?: string;
    itemCount: number;
    errorCode?: string;
    details?: Record<string, unknown>;
  }>;
  // Current processing step description
  processingStep?: string;
  // Short document/source summary from backend
  contentSummary?: string;
  // Title from backend
  title?: string;
}

export interface DocumentVersion {
  version: number;
  createdAt: string;
  size: number;
  indexedAt?: string;
}

export interface Chunk {
  id: string;
  documentId: string;
  content: string;
  page?: number;
  pageEnd?: number;
  bbox?: Record<string, any> | null;
  section?: string;
  score?: number;
}

export interface Conversation {
  id: string;
  workspaceId: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messageCount: number;
  isPinned?: boolean;
  isArchived?: boolean;
  note?: string | null;
}

export interface ConversationPage {
  items: Conversation[];
  total: number;
  limit: number;
  offset: number;
}

interface ConversationApiPayload {
  id: string;
  workspace_id?: string;
  workspaceId?: string;
  title?: string;
  created_at?: string;
  createdAt?: string;
  updated_at?: string;
  updatedAt?: string;
  message_count?: number;
  messageCount?: number;
  is_pinned?: boolean;
  isPinned?: boolean;
  is_archived?: boolean;
  isArchived?: boolean;
  note?: string | null;
}

export interface Message {
  id: string;
  conversationId: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  model?: string;
  latencyMs?: number;
  tokenUsage?: { prompt: number; completion: number };
  contextStats?: { memory_tokens: number; chunk_tokens: number; total_tokens: number };
  paragraphCitations?: Record<string, number[]>;
  messageMetadata?: Record<string, any>;
  mode?: string;
  quality?: Record<string, any>;
  qualityWarnings?: any[];
  images?: string[];
  isImageResponse?: boolean;
  createdBy?: string;
  createdAt: string;
  attachedImage?: string;
}

export interface Citation {
  id?: string;
  chunkId?: string;
  evidenceId?: string;
  documentId?: string;
  documentTitle?: string;  // Changed from documentName to match backend
  content?: string;
  page?: number;
  pageEnd?: number;
  provenance?: Array<{
    page_idx?: number;
    bbox?: Record<string, unknown>;
    timestamp_start?: number;
    timestamp_end?: number;
  }>;
  score: number;
  relevanceScore?: number;
  rawScore?: number;
  scoreSource?: string;
  quote?: string;
  displayIndex?: number;
  modality?: string;
  locator?: Record<string, unknown>;
}

export interface ChatQualityWarning {
  type: string;
  severity: string;
  message: string;
}

export interface StudyToolCall {
  tool?: string;
  arguments?: Record<string, unknown>;
  outcome?: 'success' | 'empty' | 'error' | string;
  duration_ms?: number;
  result?: {
    run_id?: string;
    artifact_type?: string;
    title?: string;
    status?: StudyTransformationRun['status'];
    stage?: string;
    progress?: number;
    url?: string;
    error_code?: string;
    total?: number;
    total_documents?: number;
    documents?: Array<{ id?: string; title?: string; status?: string }>;
    evidence?: {
      kind?: string;
      workspace_id?: string;
      observed_at?: string;
      citation_policy?: string;
    };
    [key: string]: unknown;
  };
}

export interface ContextUsage {
  version: string;
  surface: 'chat' | 'agent' | 'group';
  items?: Array<{ id: string; kind: string; source_id: string; revision: number }>;
  memory_items?: Array<{ id: string; revision: number }>;
  memory_scope?: 'agent' | 'group';
  recall_method?: string;
  memory_recall_method?: string;
}

export interface DocumentFileLink { artifact_id: string; filename: string; format?: string }

export interface TeamTaskMetadata {
  id: string;
  key: string;
  title: string;
  expected_output: string;
  depends_on: string[];
  state: string;
  reason?: string | null;
  assignee?: AgentIdentity | null;
}

export interface ChatRuntimeMetadata {
  document_files?: DocumentFileLink[];
  document_file_error?: string;
  context_usage?: ContextUsage;
  source_policy?: SourcePolicy;
  model?: string;
  provider?: string;
  citations?: Citation[];
  paragraph_citations?: Record<string, number[]>;
  quality?: Record<string, unknown>;
  quality_warnings?: ChatQualityWarning[];
  images?: string[];
  is_image_response?: boolean;
  mode?: string;
  image_generation_mode?: boolean;
  cache?: { hit?: boolean; [key: string]: unknown };
  tool_calls?: StudyToolCall[];
  model_requested?: string;
  model_used?: string;
  execution_mode?: 'auto' | 'fast' | 'rag' | 'multi_agent';
  agent_variant?: 'p0' | 'p1' | 'p2' | 'p3';
  agent_run_id?: string;
  responding_agent?: AgentIdentity | null;
  collaboration?: Array<{ id: string; author: AgentIdentity; recipient?: AgentIdentity; task?: TeamTaskMetadata; kind: string; content: string; cited_content?: string; citations?: import('@/utils/citationParser').Citation[]; recipient_id: string | null; reply_to: string | null; sequence: number; actor_run_id?: string; actor_session_id?: string; metrics?: AgentReplyMetrics; source_policy?: SourcePolicy; context_usage?: ContextUsage; artifact?: { artifact_id: string; filename: string; draft: boolean } }>;
  responding_agent_metrics?: AgentReplyMetrics;
  group_revision?: number | null;
  group_coordinator?: AgentIdentity | null;
  agent_status?: string;
  agent_trace?: AgentEventEnvelope[];
  learning_decision?: LearningDecision;
  [key: string]: unknown;
}

export interface AgentReplyMetrics {
  status?: 'completed';
  actor_run_id?: string;
  model_used?: string | null;
  provider?: string | null;
  input_tokens?: number;
  output_tokens?: number;
  total_tokens?: number;
  usage_source?: 'provider' | 'estimated';
  latency_ms?: number;
}

export interface SourcePolicy {
  version: string;
  state: 'supported' | 'partial' | 'missing' | 'conflict' | 'unavailable' | 'error';
  basis: 'sources' | 'background' | 'limitation';
  next_action: 'answer' | 'retrieve' | 'ask_source' | 'offer_web' | 'retry';
  source_only?: boolean;
  supported_claims?: number;
  assessed_claims?: number;
  assistance?: 'none' | 'general' | 'guidance';
  sources?: Array<{ id: string; title: string; origin: 'document' | 'web' | 'image'; url?: string | null }>;
}

export interface LearningActionCandidate {
  action_type: 'diagnostic_quiz' | 'review_concept' | 'practice_quiz' | 'review_flashcards' | 'create_study_plan';
  title: string;
  concept_key?: string;
  priority_score: number;
  expected_benefit: number;
  estimated_minutes: number;
  difficulty: 'foundation' | 'standard' | 'advanced';
  rationale_summary: string;
  evidence_ids: string[];
  approval_required: boolean;
}

export interface LearningDecision {
  primary_action: LearningActionCandidate;
  alternatives: LearningActionCandidate[];
  confidence: number;
  rationale_summary: string;
  profile_confidence: number;
  algorithm_version: string;
  approval_required: boolean;
  score_semantics?: 'heuristic_not_probability';
}

export interface HumanApproval {
  id: string;
  run_id: string;
  decision_id: string;
  requested_action: string;
  status: 'pending' | 'approved' | 'rejected';
  resolved_by?: string;
  execution_job_id?: string;
  comment?: string;
  requested_at: string;
  resolved_at?: string;
}

export interface AgentEventEnvelope {
  event_id: string;
  schema_version: string;
  run_id: string;
  sequence: number;
  event_type: 'run_started' | 'resume_queued' | 'run_resumed' | 'step_started' | 'agent_message' | 'agent_activity' | 'evidence_found' | 'learning_decision' | 'approval_required' | 'approval_resolved' | 'verification' | 'replanned' | 'completed' | 'failed';
  occurred_at: string;
  payload: Record<string, unknown>;
}

export interface AgentRun {
  id: string;
  workspace_id: string;
  user_id: string;
  conversation_id?: string;
  request_message_id?: string;
  goal: string;
  route: string;
  variant: 'p0' | 'p1' | 'p2' | 'p3';
  status: string;
  workflow_version: string;
  state_version: number;
  state: Record<string, unknown>;
  plan: Array<Record<string, unknown>>;
  budget: Record<string, unknown>;
  provenance: Record<string, unknown>;
  trace_id?: string;
  error_code?: string;
  created_at: string;
  updated_at?: string;
  completed_at?: string;
}

export interface AgentRunControl {
  id: string;
  conversation_id: string;
  request_message_id: string | null;
  response_message_id: string | null;
  request_source?: 'new_message' | 'edit_reprocess' | null;
  status: string;
  state_version: number;
  event_sequence: number;
  error_code: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentStep {
  id: string;
  run_id: string;
  step_key: string;
  sequence: number;
  agent: string;
  objective: string;
  status: string;
  attempt: number;
  input_summary?: string;
  output_summary?: string;
  confidence?: number;
  provider_used?: string;
  model_used?: string;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  error_code?: string;
}

export interface WorkspaceImage {
  url: string;
  conversation_id: string;
  conversation_title?: string;
  message_id?: string;
  role?: string;
  created_at: string;
}

export interface ChatStreamOptions {
  webResearchId?: string;
  agentId?: string;
  agentRevision?: number;
  idempotencyKey?: string;
  sourceConstraint?: 'source_only';
  model?: string;
  documentIds?: string[];
  workspaceId?: string;
  hasImage?: boolean;
  imageData?: string;
  imageMimeType?: string;
  imageGenerationMode?: boolean;
  executionMode?: 'auto' | 'fast' | 'rag' | 'multi_agent';
  agentVariant?: 'p0' | 'p1' | 'p2' | 'p3';
  maxAgentSteps?: number;
  maxReplans?: number;
  approvalMode?: 'auto' | 'manual';
  onProgress?: (step: string, progress: number, message?: string) => void;
  onToken?: (token: string, index: number) => void;
  onMetadata?: (metadata: ChatRuntimeMetadata) => void;
  onError?: (message: string, code?: string) => void;
  onDone?: (totalTimeMs: number) => void;
  onCitations?: (citations: Citation[]) => void;
  onSaved?: (messageId: string, conversationId?: string, conversationTitle?: string, userMessageId?: string) => void;
  onSavedDetails?: (saved: ChatSavedDetails) => void;
  onQualityWarning?: (warning: ChatQualityWarning) => void;
  onReplaceResponse?: (newContent: string) => void;
  onAgentEvent?: (event: AgentEventEnvelope) => void;
  signal?: AbortSignal;
}

export interface ChatSavedDetails {
  message_id: string;
  user_message_id?: string;
  conversation_id?: string;
  conversation_title?: string;
  revision?: number;
  page_hash?: string;
}

export type NotebookAssistantStreamOptions = Pick<ChatStreamOptions, 'signal' | 'onProgress' | 'onToken' | 'onMetadata' | 'onError' | 'onDone' | 'onReplaceResponse'> & {
  onSaved?: (saved: NotebookAssistantSaved) => void;
};

export interface Category {
  id: string;
  workspaceId: string;
  name: string;
  slug: string;
  description?: string;
  contentSummary?: string;
  keywords: string[];
  icon?: string;
  color?: string;
  displayOrder: number;
  isAutoGenerated: boolean;
  documentCount: number;
}

export interface Job {
  id: string;
  type: 'ocr' | 'index' | 'convert';
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  progress: number;
  message?: string;
  result?: any;
  error?: string;
  createdAt: string;
  updatedAt: string;
  completedAt?: string;
}

export interface AIModel {
  id: string;
  displayId: string;
  upstreamId: string;
  isAlias: boolean;
  name: string;
  provider: string;
  type: 'text' | 'image' | 'thinking';
  available: boolean;
  availabilityStatus?: 'available' | 'key_verified' | 'invalid_key' | 'configured_unverified' | 'missing_key' | 'missing_configuration' | 'no_account' | 'account_disabled' | 'no_quota' | 'model_not_listed' | 'model_access_denied' | 'check_failed';
  accessStatus?: 'verified_recently' | 'unverified' | 'temporarily_denied' | 'not_applicable';
  catalogSource?: 'supported_catalog' | 'account_reported' | 'provider_reported';
  quota?: number;
  quotaKind?: 'model_quota' | 'daily_requests' | 'free_allowance';
  remainingCredits?: number;
  priority?: number;
  description?: string;
  recommendedFor?: string[];
}

export interface ProviderHealth {
  name: string;
  available: boolean;
  responseTimeMs?: number;
  quotaExceeded?: boolean;
  lastCheck?: string;
}

export interface UsageStats {
  totalRequests: number;
  totalTokens: number;
  totalCost: number;
  byProvider: Record<string, { requests: number; tokens: number; cost: number }>;
  byModel: Record<string, { requests: number; tokens: number; cost: number }>;
}

export interface StudyQuizQuestion {
  id: string;
  question: string;
  options: string[];
  correctIndex: number;
  explanation: string;
  difficulty?: 'easy' | 'medium' | 'hard';
  skill?: string;
  sourceHint?: string;
}

export interface StudySourceChunk {
  chunkId: string;
  documentId: string;
  documentTitle: string;
  content: string;
  page?: number;
  chunkIndex?: number;
  score?: number;
  scoreSource?: string;
}

export type StudyTransformationRunStatus =
  | 'QUEUED'
  | 'RUNNING'
  | 'RETRYING'
  | 'DONE'
  | 'ERROR'
  | 'CANCELED';

export interface StudyTransformationRun {
  id: string;
  workspaceId: string;
  artifactType: string;
  title: string;
  status: StudyTransformationRunStatus;
  stage: string;
  progress: number;
  error?: string;
  traceId: string;
  attempt: number;
  maxAttempts: number;
  result: Record<string, any>;
  quality: Record<string, any>;
  createdAt: string;
  updatedAt?: string;
  startedAt?: string;
  finishedAt?: string;
}

export interface StudyArtifactExportStatus {
  artifactId: string;
  extension: 'md' | 'mp3' | 'mp4' | 'txt' | 'csv' | 'json' | 'docx' | 'xlsx' | 'pdf' | 'pptx';
  status: 'queued' | 'processing' | 'completed' | 'failed';
  progress: number;
  stage: string;
  error?: string;
  downloadReady: boolean;
}

export interface CreateStudyTransformationRunPayload {
  workspaceId: string;
  artifactType: string;
  title: string;
  instruction: string;
  sourceText?: string;
  documentIds?: string[];
  model?: string;
  count: number;
  outputLanguage?: 'vi' | 'en';
  multipleChoiceCount?: number;
  essayCount?: number;
  summaryLevel?: 'short' | 'standard' | 'detailed';
  idempotencyKey: string;
}

export interface StudyQuizSet {
  id: string;
  workspaceId: string;
  title: string;
  sourceMode: string;
  documentIds: string[];
  questions: StudyQuizQuestion[];
  sourceChunks: StudySourceChunk[];
  bestScore?: number;
  lastScore?: number;
  lastTotal?: number;
  meta?: Record<string, any>;
  createdAt: string;
  updatedAt?: string;
}

export interface StudyFlashcard {
  id: string;
  front: string;
  back: string;
  source: string;
  status?: 'known' | 'review';
  reviewCount?: number;
  intervalDays?: number;
  lastReviewedAt?: string;
  nextReviewAt?: string;
}

export interface StudyFlashcardDeck {
  id: string;
  workspaceId: string;
  title: string;
  sourceMode: string;
  documentIds: string[];
  cards: StudyFlashcard[];
  sourceChunks: StudySourceChunk[];
  meta?: Record<string, any>;
  createdAt: string;
  updatedAt?: string;
}

export interface CreateStudyPracticePayload {
  workspaceId: string;
  title?: string;
  sourceText?: string;
  topic?: string;
  instruction?: string;
  count: number;
  documentIds?: string[];
  model?: string;
}

export interface StudyAIEditPayload {
  workspaceId: string;
  instruction: string;
  selectedText: string;
  fullText?: string;
  mode: 'rewrite' | 'expand' | 'summarize' | 'insert_after';
  model?: string;
}

export interface StudyAIEditResult {
  editedText: string;
  provider: string;
  modelUsed: string;
  mode: string;
}

export interface StudyArtifact {
  id: string;
  workspaceId: string;
  title: string;
  artifactType: string;
  contentMarkdown: string;
  sourceMode: string;
  documentIds: string[];
  sourceChunks: StudySourceChunk[];
  meta?: Record<string, any>;
  createdAt: string;
  updatedAt?: string;
}

export interface StudyArtifactSummary {
  id: string;
  workspaceId: string;
  title: string;
  artifactType: string;
  createdAt: string;
  updatedAt?: string;
  learningProgress?: Record<string, unknown>;
  progressUpdatedAt?: string;
  studyStatus?: { status?: 'in_progress' | 'completed'; updated_at?: string };
}

export interface PersonalLearnerProfile {
  user_id: string;
  workspace_id: string;
  concepts: Array<{ concept_key: string; title: string; mastery: number; confidence: number; attempts: number; last_observed_at?: string; next_review_at?: string; source_ids: string[] }>;
  goals: Array<{ id: string; title: string; target_date?: string; available_minutes_per_day?: number }>;
  profile_confidence: number;
  generated_at: string;
  context?: {
    window_days: number; messages_scanned: number; messages_limit: number; chat_truncated: boolean;
    chat_requests: Array<{ kind: 'examples' | 'step_by_step' | 'concise' | 'visual' | 'teach_first' | 'practice_first'; preferred: boolean; message_id: string; conversation_id: string; observed_at: string }>;
    recent_activity: Array<{ kind: 'artifact' | 'task'; source_id: string; title: string; observed_at: string }>;
  };
  quiz_trends?: Array<{ quiz_id: string; title: string; previous_percent: number; latest_percent: number; previous_at: string; latest_at: string }>;
  suggested_step?: { action_type: 'diagnostic_quiz' | 'review_concept' | 'practice_quiz' | 'review_flashcards' | 'create_study_plan'; concept_key: string | null; topic: string | null; estimated_minutes: number; rationale: string } | null;
}

export interface CreateStudyArtifactPayload {
  workspaceId: string;
  title: string;
  artifactType: string;
  contentMarkdown: string;
  sourceMode?: string;
  documentIds?: string[];
  sourceChunks?: StudySourceChunk[];
  meta?: Record<string, any>;
}

export interface GenerateStudyArtifactPayload {
  workspaceId: string;
  title: string;
  artifactType: string;
  instruction: string;
  sourceText?: string;
  documentIds?: string[];
  model?: string;
}

export interface StudyArtifactVisual {
  sceneIndex: number;
  provider: string;
  model: string;
  imagePath: string;
}

export interface SaveStudyOutputToNotebookPayload {
  workspaceId: string;
  outputKind: 'artifact' | 'quiz' | 'flashcards';
  outputId: string;
  title: string;
  content: string;
}

// ============================================================================
// API Client Class
// ============================================================================

export class ApiRequestError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
  ) {
    super(message);
    this.name = 'ApiRequestError';
  }
}

class ApiClient {
  private baseUrl: string;
  private accessToken: string | null = null;
  private refreshToken: string | null = null;
  private refreshPromise: Promise<boolean> | null = null;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
    this.loadTokens();
  }

  private loadTokens() {
    const saved = readStoredSession();
    this.accessToken = saved.accessToken;
    this.refreshToken = saved.refreshToken;
  }

  private saveTokens(tokens: AuthTokens, user?: User) {
    this.accessToken = tokens.accessToken;
    this.refreshToken = tokens.refreshToken;
    writeStoredTokens(tokens, user);
  }

  public setTokens(tokens: AuthTokens) {
    this.saveTokens(tokens);
  }

  public getGoogleLoginUrl(browserNonceHash: string): string {
    const params = new URLSearchParams({ browser_nonce_hash: browserNonceHash, frontend_origin: window.location.origin });
    return `${this.baseUrl}/api/v1/auth/google/login?${params}`;
  }

  public clearTokens(preserveStorage = false) {
    this.accessToken = null;
    this.refreshToken = null;
    this.refreshPromise = null;
    if (!preserveStorage) {
      localStorage.removeItem('accessToken');
      localStorage.removeItem('refreshToken');
      localStorage.removeItem(AUTH_STORAGE_KEY);
    }
  }

  private emitUnauthorized() {
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('auth:unauthorized'));
    }
  }

  /**
   * Fetch an authenticated resource and retry once after refreshing the token.
   * This is required for streaming requests, which do not use request().
   */
  private async fetchWithAuthRetry(input: RequestInfo | URL, options: RequestInit): Promise<Response> {
    const generation = sessionGeneration();
    const sentAccessToken = this.accessToken;
    const execute = () => {
      const headers = new Headers(options.headers);
      if (this.accessToken) {
        headers.set('Authorization', `Bearer ${this.accessToken}`);
      } else {
        headers.delete('Authorization');
      }
      return fetch(input, { ...options, headers });
    };

    let response = await execute();
    assertCurrentSession(generation);
    if (response.status !== 401) return response;

    if (await this.refreshAfterUnauthorized(sentAccessToken)) {
      assertCurrentSession(generation);
      try {
        await response.body?.cancel();
      } catch {
        // The 401 response may not expose a readable body in every browser.
      }
      response = await execute();
      assertCurrentSession(generation);
    }

    if (response.status === 401) {
      this.emitUnauthorized();
    }
    return response;
  }

  public async request<T>(
    endpoint: string,
    options: RequestInit = {},
    requireAuth: boolean = false,
    timeoutMs: number = 60000 // 60 seconds default
  ): Promise<T> {
    const generation = sessionGeneration();
    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;
    const headers: Record<string, string> = {
      ...(!isFormData ? { 'Content-Type': 'application/json' } : {}),
      ...(options.headers as Record<string, string>),
    };

    if (requireAuth && this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`;
    }
    const sentAccessToken = this.accessToken;

    // Create abort controller for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        ...options,
        headers,
        signal: controller.signal,
      });
      assertCurrentSession(generation);

      if (response.status === 401 && requireAuth) {
        // Check if this is NOT a refresh call to avoid infinite loop
        const isRefreshCall = endpoint.includes('/auth/refresh');

        if (!isRefreshCall && this.refreshToken) {
          const refreshed = await this.refreshAfterUnauthorized(sentAccessToken);
          assertCurrentSession(generation);
          if (refreshed) {
            headers['Authorization'] = `Bearer ${this.accessToken}`;
            const retryOptions = endpoint === '/api/v1/auth/logout'
              ? { ...options, body: JSON.stringify({ refresh_token: this.refreshToken }) }
              : options;
            const retryResponse = await fetch(`${this.baseUrl}${endpoint}`, {
              ...retryOptions,
              headers,
              signal: controller.signal,
            });
            assertCurrentSession(generation);
            if (!retryResponse.ok) {
              throw await this.parseError(retryResponse);
            }
            if (retryResponse.status === 204 || retryResponse.headers.get('content-length') === '0') {
              return undefined as T;
            }
            const data = await retryResponse.json();
            assertCurrentSession(generation);
            return data;
          }
        }

        // Emit unauthorized event for auth context to handle
        if (!isRefreshCall && typeof window !== 'undefined') {
          console.log('[API] 401 Unauthorized - emitting auth:unauthorized event');
          window.dispatchEvent(new CustomEvent('auth:unauthorized'));
        }

        // Always throw error for 401 to stop the request chain
        throw new ApiRequestError('Unauthorized - please login again', 401, 'UNAUTHORIZED');
      }

      if (!response.ok) {
        throw await this.parseError(response);
      }

      // Handle 204 No Content responses (e.g., DELETE operations)
      if (response.status === 204 || response.headers.get('content-length') === '0') {
        return undefined as T;
      }

      const data = await response.json();
      assertCurrentSession(generation);
      return data;
    } catch (error) {
      if (!isCurrentSession(generation)) throw new DOMException('Session changed', 'AbortError');
      if (error instanceof Error && error.name === 'AbortError') {
        throw new Error('Request timeout - server took too long to respond');
      }
      throw error;
    } finally {
      clearTimeout(timeoutId);
    }

  }

  private async parseError(response: Response): Promise<ApiRequestError> {
    try {
      const data = await response.json() as {
        error?: { code?: unknown; message?: unknown };
        detail?: unknown;
        message?: unknown;
      };
      const detail = data.detail;
      const detailMessage = typeof detail === 'string'
        ? detail
        : detail && typeof detail === 'object' && 'message' in detail
          ? String((detail as { message: unknown }).message)
          : undefined;
      const message = typeof data.error?.message === 'string'
        ? data.error.message
        : detailMessage || (typeof data.message === 'string' ? data.message : `HTTP ${response.status}`);
      const code = typeof data.error?.code === 'string' ? data.error.code : undefined;
      return new ApiRequestError(message, response.status, code);
    } catch {
      return new ApiRequestError(`HTTP ${response.status}`, response.status);
    }
  }

  // ==========================================================================
  // Auth Endpoints
  // ==========================================================================

  async register(email: string, password: string, name: string): Promise<User> {
    // Backend expects: { email, password, full_name }
    // Backend returns: { user: UserResponse, message: string }
    const data = await this.request<{ user: any }>(
      '/api/v1/auth/register',
      { method: 'POST', body: JSON.stringify({ email, password, full_name: name }) }
    );
    // Note: Register doesn't return tokens, user needs to login after
    return this.normalizeUser(data.user);
  }

  async login(email: string, password: string): Promise<User> {
    // Backend expects: { email, password }
    // Backend returns: { access_token, refresh_token, token_type, expires_in, user }
    const data = await this.request<{
      access_token: string;
      refresh_token: string;
      token_type: string;
      expires_in: number;
      user: any;
    }>(
      '/api/v1/auth/login',
      { method: 'POST', body: JSON.stringify({ email, password }) }
    );

    this.saveTokens({
      accessToken: data.access_token,
      refreshToken: data.refresh_token,
      tokenType: data.token_type,
      expiresIn: data.expires_in,
    }, this.normalizeUser(data.user));

    return this.normalizeUser(data.user);
  }

  async completeOAuthLogin(code: string, browserNonce: string): Promise<User> {
    const generation = sessionGeneration();
    try {
      const data = await this.request<{
        access_token: string;
        refresh_token: string;
        token_type: string;
        expires_in: number;
        user: any;
      }>(
        '/api/v1/auth/google/exchange',
        { method: 'POST', body: JSON.stringify({ code, browser_nonce: browserNonce }) }
      );
      this.saveTokens({
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
        tokenType: data.token_type,
        expiresIn: data.expires_in,
      }, this.normalizeUser(data.user));
      return this.normalizeUser(data.user);
    } catch (error) {
      if (isCurrentSession(generation)) this.clearTokens();
      throw error;
    }
  }

  async logout(): Promise<void> {
    const generation = sessionGeneration();
    try {
      await this.request('/api/v1/auth/logout', {
        method: 'POST',
        ...(this.refreshToken ? { body: JSON.stringify({ refresh_token: this.refreshToken }) } : {}),
      }, true);
    } finally {
      if (isCurrentSession(generation)) this.clearTokens();
    }
  }

  private async refreshAfterUnauthorized(sentAccessToken: string | null): Promise<boolean> {
    // A delayed 401 for an old token must not rotate the newly refreshed session.
    if (this.accessToken && this.accessToken !== sentAccessToken) return true;
    return Boolean(this.refreshToken) && this.refreshAccessToken();
  }

  private async refreshAccessToken(): Promise<boolean> {
    if (this.refreshPromise) return this.refreshPromise;
    const generation = sessionGeneration();
    const originalToken = this.accessToken;
    const adoptRotation = () => {
      const saved = readStoredSession();
      const subject = tokenSubject(originalToken);
      if (!subject || !saved.accessToken || !saved.refreshToken || saved.accessToken === originalToken || tokenSubject(saved.accessToken) !== subject) return false;
      this.accessToken = saved.accessToken; this.refreshToken = saved.refreshToken;
      window.dispatchEvent(new Event(TOKENS_REFRESHED_EVENT));
      return true;
    };
    const rotate = async () => {
      assertCurrentSession(generation);
      if (adoptRotation()) return true;
      try {
        const data = await this.request<{
          access_token: string;
          refresh_token: string;
          token_type: string;
          expires_in: number;
          user: any;
        }>('/api/v1/auth/refresh', {
          method: 'POST',
          body: JSON.stringify({ refresh_token: this.refreshToken }),
        });

        this.saveTokens({
          accessToken: data.access_token,
          refreshToken: data.refresh_token,
          tokenType: data.token_type,
          expiresIn: data.expires_in,
        }, this.normalizeUser(data.user));
        window.dispatchEvent(new Event(TOKENS_REFRESHED_EVENT));
        return true;
      } catch (error) {
        assertCurrentSession(generation);
        if (adoptRotation()) return true;
        if (isTerminalAuthError(error)) { this.clearTokens(); return false; }
        throw error;
      }
    };
    // Refresh tokens are single-use. Serialize rotation across tabs, then reread.
    const pending = navigator.locks ? navigator.locks.request('thedocai:refresh-token', rotate) : rotate();
    this.refreshPromise = pending;

    try {
      return await pending;
    } finally {
      if (this.refreshPromise === pending) this.refreshPromise = null;
    }
  }

  async getMe(): Promise<User> {
    const data = await this.request<any>('/api/v1/auth/me', {}, true);
    return this.normalizeUser(data);
  }

  async getRecentAccountActivity(limit = 20): Promise<RecentAccountActivityItem[]> {
    const data = await this.request<{ items: Array<{
      id: string; type: RecentAccountActivityItem['type']; occurred_at: string;
      title?: string; detail?: string;
    }> }>(`/api/v1/auth/recent-activity?limit=${limit}`, {}, true);
    return data.items.map((item) => ({
      id: item.id, type: item.type, occurredAt: item.occurred_at,
      title: item.title, detail: item.detail,
    }));
  }

  async getNotifications(options: { unreadOnly?: boolean; limit?: number; offset?: number; category?: string } = {}): Promise<NotificationListResponse> {
    const query = new URLSearchParams();
    if (options.unreadOnly) query.set('unread_only', 'true');
    if (options.category) query.set('category', options.category);
    query.set('limit', String(options.limit ?? 20));
    query.set('offset', String(options.offset ?? 0));
    const data = await this.request<any>(`/api/v1/notifications/inbox?${query}`, {}, true);
    return {
      items: (data.items || []).map((item: any) => this.normalizeNotification(item)),
      total: data.total || 0,
      unreadCount: data.unread_count ?? data.unreadCount ?? 0,
      limit: data.limit || options.limit || 20,
      offset: data.offset || options.offset || 0,
    };
  }

  async createReviewReminder(timezoneName: string): Promise<{ created: boolean }> {
    return this.request<{ created: boolean }>(
      `/api/v1/notifications/review-reminder?timezone_name=${encodeURIComponent(timezoneName)}`,
      { method: 'POST' },
      true,
    );
  }

  async markNotificationRead(notificationId: string): Promise<AppNotification> {
    const data = await this.request<any>(`/api/v1/notifications/${notificationId}/read`, { method: 'PUT' }, true);
    return this.normalizeNotification(data);
  }

  async markAllNotificationsRead(): Promise<void> {
    await this.request('/api/v1/notifications/read-all', { method: 'PUT' }, true);
  }

  async requestOtp(email: string, intentId: string = 'password_reset'): Promise<{ alreadySent?: boolean; expiresLeft?: number; cooldownLeft?: number; message?: string }> {
    // Backend expects: { email, intent_id }
    // Backend returns: { message, expires_in, already_sent, expires_left, cooldown_left }
    const data = await this.request<{
      message: string;
      expires_in?: number;
      already_sent?: boolean;
      expires_left?: number;
      cooldown_left?: number;
    }>('/api/v1/auth/otp/request', {
      method: 'POST',
      body: JSON.stringify({ email, intent_id: intentId }),
    });
    return {
      alreadySent: data.already_sent,
      expiresLeft: data.expires_left ?? data.expires_in ?? 300,
      cooldownLeft: data.cooldown_left ?? 60,
      message: data.message,
    };
  }

  async verifyOtp(email: string, otp: string, intentId: string = 'password_reset'): Promise<{ valid: boolean; message: string; attemptsLeft?: number; lockedOrExpired?: boolean }> {
    // Backend expects: { email, intent_id, otp }
    // Backend returns: { valid, message, attempts_left, locked_or_expired }
    const data = await this.request<{ valid: boolean; message: string; attempts_left?: number; locked_or_expired?: boolean }>('/api/v1/auth/otp/verify', {
      method: 'POST',
      body: JSON.stringify({ email, intent_id: intentId, otp }),
    });
    return {
      valid: data.valid,
      message: data.message,
      attemptsLeft: data.attempts_left,
      lockedOrExpired: data.locked_or_expired,
    };
  }

  async forgotPassword(email: string, otp: string, newPassword: string): Promise<void> {
    // Backend expects: { email, otp, new_password }
    await this.request('/api/v1/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email, otp, new_password: newPassword }),
    });
  }

  async changePassword(currentPassword: string, newPassword: string, otp: string): Promise<void> {
    // Backend expects: { otp, current_password, new_password }
    await this.request('/api/v1/auth/change-password', {
      method: 'POST',
      body: JSON.stringify({
        otp,
        current_password: currentPassword,
        new_password: newPassword
      }),
    }, true);
  }

  getExecutionSummary(params: { minutes: number; surface?: ExecutionSurface }, signal?: AbortSignal): Promise<ExecutionSummary> {
    const query = new URLSearchParams({ minutes: String(params.minutes) });
    if (params.surface) query.set('surface', params.surface);
    return this.executionDiagnosticsRequest('summary?' + query, { signal });
  }

  getExecutionSpans(params: { minutes: number; surface?: ExecutionSurface; offset: number }, signal?: AbortSignal): Promise<ExecutionPage> {
    const query = new URLSearchParams({ minutes: String(params.minutes), offset: String(params.offset) });
    if (params.surface) query.set('surface', params.surface);
    return this.executionDiagnosticsRequest('spans?' + query, { signal });
  }

  getExecutionTrace(traceId: string, offset: number, signal?: AbortSignal): Promise<ExecutionPage> {
    return this.executionDiagnosticsRequest('traces/' + encodeURIComponent(traceId) + '?offset=' + offset, { signal });
  }

  acknowledgeExecutionAlert(key: string): Promise<{ alert_key: string; acknowledged_at: string }> {
    return this.executionDiagnosticsRequest('alerts/' + encodeURIComponent(key) + '/ack', { method: 'POST' });
  }

  private async executionDiagnosticsRequest<T>(path: string, options: RequestInit): Promise<T> {
    const generation = sessionGeneration();
    const response = await this.fetchWithAuthRetry(this.baseUrl + '/api/v1/admin/ai-execution/' + path, {
      ...options, cache: 'no-store', headers: { 'Content-Type': 'application/json' },
    });
    if (!response.ok) throw await this.parseError(response);
    const data: T = await response.json();
    assertCurrentSession(generation);
    options.signal?.throwIfAborted();
    return data;
  }

  async getAdminUsers(params: { q?: string; role?: 'ADMIN' | 'USER' | 'admin' | 'user'; includeInactive?: boolean; limit?: number; offset?: number } = {}): Promise<AdminUserListResponse> {
    const search = new URLSearchParams();
    if (params.q) search.set('q', params.q);
    if (params.role) search.set('role', params.role);
    if (params.includeInactive !== undefined) search.set('include_inactive', String(params.includeInactive));
    if (params.limit) search.set('limit', String(params.limit));
    if (params.offset) search.set('offset', String(params.offset));
    const query = search.toString();
    const data = await this.request<any>(`/api/v1/admin/users${query ? `?${query}` : ''}`, {}, true);
    return {
      users: (data.users || []).map((user: any) => this.normalizeAdminUser(user)),
      total: data.total || 0,
      limit: data.limit || params.limit || 50,
      offset: data.offset || params.offset || 0,
      activeCount: data.active_count || 0,
      adminCount: data.admin_count || 0,
      inactiveCount: data.inactive_count || 0,
    };
  }

  async getAdminUserWorkspaces(userId: string): Promise<AdminWorkspace[]> {
    const data = await this.request<any>(`/api/v1/admin/users/${userId}/workspaces`, {}, true);
    return (data.workspaces || []).map((workspace: any) => this.normalizeAdminWorkspace(workspace));
  }

  async createAdminUserWorkspace(userId: string, name: string): Promise<AdminWorkspace> {
    const data = await this.request<any>(`/api/v1/admin/users/${userId}/workspaces`, {
      method: 'POST',
      body: JSON.stringify({ name }),
    }, true);
    return this.normalizeAdminWorkspace(data);
  }

  async updateAdminWorkspace(workspaceId: string, name: string): Promise<void> {
    await this.request(`/api/v1/admin/workspaces/${workspaceId}`, {
      method: 'PATCH',
      body: JSON.stringify({ name }),
    }, true);
  }

  async deleteAdminWorkspace(workspaceId: string): Promise<void> {
    await this.request(`/api/v1/admin/workspaces/${workspaceId}`, { method: 'DELETE' }, true);
  }

  async updateAdminWorkspaceMembership(
    userId: string,
    workspaceId: string,
    role: 'EDITOR' | 'VIEWER'
  ): Promise<void> {
    await this.request(`/api/v1/admin/users/${userId}/workspaces/${workspaceId}/membership`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    }, true);
  }

  async removeAdminWorkspaceMembership(userId: string, workspaceId: string): Promise<void> {
    await this.request(
      `/api/v1/admin/users/${userId}/workspaces/${workspaceId}/membership`,
      { method: 'DELETE' },
      true
    );
  }

  async transferAdminWorkspaceOwner(workspaceId: string, newOwnerId: string): Promise<void> {
    await this.request(`/api/v1/admin/workspaces/${workspaceId}/transfer-owner`, {
      method: 'POST',
      body: JSON.stringify({ new_owner_id: newOwnerId }),
    }, true);
  }

  async createAdminUser(data: { email: string; password: string; fullName?: string; role: 'ADMIN' | 'USER' | 'admin' | 'user'; isActive?: boolean }): Promise<AdminUser> {
    const response = await this.request<any>('/api/v1/admin/users', {
      method: 'POST',
      body: JSON.stringify({
        email: data.email,
        password: data.password,
        full_name: data.fullName,
        role: data.role,
        is_active: data.isActive ?? true,
      }),
    }, true);
    return this.normalizeAdminUser(response);
  }

  async updateAdminUser(userId: string, data: { fullName?: string; isActive?: boolean }): Promise<AdminUser> {
    const response = await this.request<any>(`/api/v1/admin/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify({
        full_name: data.fullName,
        is_active: data.isActive,
      }),
    }, true);
    return this.normalizeAdminUser(response);
  }

  async uploadAdminUserAvatar(userId: string, file: File): Promise<AdminUser> {
    const formData = new FormData();
    formData.append('file', file);
    const response = await this.request<unknown>(`/api/v1/admin/users/${userId}/avatar`, {
      method: 'POST',
      body: formData,
    }, true);
    return this.normalizeAdminUser(response);
  }

  async deleteAdminUserAvatar(userId: string): Promise<AdminUser> {
    const response = await this.request<unknown>(`/api/v1/admin/users/${userId}/avatar`, {
      method: 'DELETE',
    }, true);
    return this.normalizeAdminUser(response);
  }

  async updateAdminUserRole(userId: string, role: 'ADMIN' | 'USER' | 'admin' | 'user'): Promise<AdminUser> {
    const response = await this.request<any>(`/api/v1/admin/users/${userId}/role`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    }, true);
    return this.normalizeAdminUser(response);
  }

  async resetAdminUserPassword(userId: string, newPassword: string): Promise<void> {
    await this.request(`/api/v1/admin/users/${userId}/reset-password`, {
      method: 'POST',
      body: JSON.stringify({ new_password: newPassword }),
    }, true);
  }

  async revokeAdminUserSessions(userId: string): Promise<void> {
    await this.request(`/api/v1/admin/users/${userId}/revoke-sessions`, {
      method: 'POST',
    }, true);
  }

  isAuthenticated(): boolean {
    return !!this.accessToken;
  }

  // Helper to normalize user response from backend
  private normalizeUser(data: any): User {
    const rawRole = String(data.role_global || data.role || 'user').toLowerCase();
    const role = rawRole === 'admin' ? 'admin' : 'user';
    const rawAvatarUrl = data.avatar_url || data.avatarUrl;
    const avatarUrl = typeof rawAvatarUrl === 'string' && rawAvatarUrl.startsWith('/')
      ? `${this.baseUrl.replace(/\/$/, '')}${rawAvatarUrl}`
      : rawAvatarUrl;
    return {
      id: data.id,
      email: data.email,
      name: data.full_name || data.name || '',
      role,
      isActive: data.is_active ?? data.isActive ?? true,
      createdAt: data.created_at || data.createdAt,
      updatedAt: data.updated_at || data.updatedAt,
      lastLogin: data.last_login_at || data.lastLogin,
      emailVerifiedAt: data.email_verified_at || data.emailVerifiedAt,
      createdBy: data.created_by || data.createdBy,
      googleId: data.google_id || data.googleId,
      avatarUrl,
    };
  }

  private normalizeNotification(data: any): AppNotification {
    return {
      id: data.id,
      recipientUserId: data.recipient_user_id || data.recipientUserId,
      senderUserId: data.sender_user_id || data.senderUserId,
      title: data.title || '',
      message: data.message || '',
      type: data.type || 'system',
      severity: data.severity || 'info',
      actionUrl: data.action_url || data.actionUrl,
      isRead: data.is_read ?? data.isRead ?? false,
      readAt: data.read_at || data.readAt,
      createdAt: data.created_at || data.createdAt,
    };
  }

  private normalizeAdminUser(data: any): AdminUser {
    return {
      ...this.normalizeUser(data),
      workspaceCount: data.workspace_count || data.workspaceCount || 0,
      conversationCount: data.conversation_count || data.conversationCount || 0,
    };
  }

  // ==========================================================================
  // Workspace Endpoints
  // ==========================================================================

  async getWorkspaces(): Promise<Workspace[]> {
    // Backend returns: { workspaces: [...], total: N }
    const data = await this.request<{ workspaces: any[]; total: number }>('/api/v1/workspaces', {}, true);
    return (data.workspaces || []).map(this.normalizeWorkspace);
  }

  // Helper to normalize workspace response from backend
  private normalizeWorkspace(data: any): Workspace {
    return {
      id: data.id,
      name: data.name,
      description: data.description,
      ownerId: data.owner_id || data.ownerId,
      answerPolicy: data.answer_policy || data.answerPolicy || 'balanced',
      confidenceThreshold: data.evidence_threshold || data.confidenceThreshold || 0.7,
      allowFunctionCalling: data.allow_function_calling ?? data.allowFunctionCalling ?? true,
      createdAt: data.created_at || data.createdAt,
      updatedAt: data.updated_at || data.updatedAt,
      memberCount: data.member_count ?? data.memberCount ?? 0,
    };
  }

  async createWorkspace(data: { name: string; description?: string; answerPolicy?: string; confidenceThreshold?: number; allowFunctionCalling?: boolean }): Promise<Workspace> {
    const result = await this.request<any>('/api/v1/workspaces', {
      method: 'POST',
      body: JSON.stringify({
        name: data.name,
        answer_policy: data.answerPolicy,
        evidence_threshold: data.confidenceThreshold,
        allow_function_calling: data.allowFunctionCalling,
      }),
    }, true);
    return this.normalizeWorkspace(result);
  }

  async getWorkspace(id: string): Promise<Workspace> {
    const data = await this.request<any>(`/api/v1/workspaces/${id}`, {}, true);
    return this.normalizeWorkspace(data);
  }

  private normalizeAdminWorkspace(data: any): AdminWorkspace {
    return {
      id: data.id,
      name: data.name,
      ownerId: data.owner_id || data.ownerId,
      ownerEmail: data.owner_email || data.ownerEmail || '',
      memberRole: String(data.member_role || data.memberRole || 'VIEWER').toUpperCase() as AdminWorkspace['memberRole'],
      memberCount: data.member_count || data.memberCount || 0,
      documentCount: data.document_count || data.documentCount || 0,
      readyDocumentCount: data.ready_document_count || data.readyDocumentCount || 0,
      processingDocumentCount: data.processing_document_count || data.processingDocumentCount || 0,
      conversationCount: data.conversation_count || data.conversationCount || 0,
      memoryCount: data.memory_count || data.memoryCount || 0,
      artifactCount: data.artifact_count || data.artifactCount || 0,
      createdAt: data.created_at || data.createdAt,
    };
  }

  async getWorkspaceOverview(id: string): Promise<WorkspaceOverview> {
    const data = await this.request<any>(`/api/v1/workspaces/${id}/overview`, {}, true);
    return {
      documentCount: data.document_count || 0,
      readyDocumentCount: data.ready_document_count || 0,
      processingDocumentCount: data.processing_document_count || 0,
      conversationCount: data.conversation_count || 0,
      memoryCount: data.memory_count || 0,
      artifactCount: data.artifact_count || 0,
      memberCount: data.member_count || 0,
    };
  }

  async updateWorkspace(id: string, data: Partial<Workspace>): Promise<Workspace> {
    const result = await this.request<any>(`/api/v1/workspaces/${id}`, {
      method: 'PUT',
      body: JSON.stringify({
        name: data.name,
        answer_policy: data.answerPolicy,
        evidence_threshold: data.confidenceThreshold,
        allow_function_calling: data.allowFunctionCalling,
      }),
    }, true);
    return this.normalizeWorkspace(result);
  }

  async deleteWorkspace(id: string): Promise<void> {
    await this.request(`/api/v1/workspaces/${id}`, { method: 'DELETE' }, true);
  }

  async getWorkspaceMembers(workspaceId: string): Promise<WorkspaceMember[]> {
    // Backend returns array of members directly
    const data = await this.request<any[]>(`/api/v1/workspaces/${workspaceId}/members`, {}, true);
    return (Array.isArray(data) ? data : []).map(this.normalizeWorkspaceMember);
  }

  // Helper to normalize workspace member response from backend
  private normalizeWorkspaceMember(data: any): WorkspaceMember {
    return {
      userId: data.user_id || data.userId,
      email: data.email,
      name: data.full_name || data.name || '',
      role: String(data.role || 'VIEWER').toUpperCase() as WorkspaceMember['role'],
      joinedAt: data.joined_at || data.joinedAt,
    };
  }

  async addWorkspaceMember(workspaceId: string, email: string, role: 'EDITOR' | 'VIEWER'): Promise<WorkspaceMember> {
    const data = await this.request<any>(`/api/v1/workspaces/${workspaceId}/members`, {
      method: 'POST',
      body: JSON.stringify({ email, role }),
    }, true);
    return this.normalizeWorkspaceMember(data);
  }

  async updateWorkspaceMemberRole(
    workspaceId: string,
    userId: string,
    role: 'EDITOR' | 'VIEWER'
  ): Promise<WorkspaceMember> {
    const data = await this.request<any>(`/api/v1/workspaces/${workspaceId}/members/${userId}`, {
      method: 'PUT',
      body: JSON.stringify({ role }),
    }, true);
    return this.normalizeWorkspaceMember(data);
  }

  async removeWorkspaceMember(workspaceId: string, userId: string): Promise<void> {
    await this.request(`/api/v1/workspaces/${workspaceId}/members/${userId}`, { method: 'DELETE' }, true);
  }

  async leaveWorkspace(workspaceId: string): Promise<void> {
    await this.request(`/api/v1/workspaces/${workspaceId}/leave`, { method: 'POST' }, true);
  }

  // ==========================================================================
  // Document Endpoints
  // ==========================================================================

  async getDocuments(workspaceId: string, params?: { search?: string; status?: string; includeArchived?: boolean }): Promise<Document[]> {
    const query = new URLSearchParams();
    query.set('workspace_id', workspaceId);
    if (params?.search) query.set('search', params.search);
    if (params?.status) query.set('status', params.status);
    if (params?.includeArchived) query.set('include_archived', 'true');
    const queryStr = query.toString();
    // Backend returns: { documents: [...], total: N }
    const items: Document[] = [];
    const seen = new Set<string>();
    for (let page = 0; page < 100; page++) {
      const data = await this.request<{ documents: any[]; total: number }>(`/api/v1/documents?${queryStr}&limit=100&skip=${page * 100}`, {}, true);
      const rows = data.documents || [];
      for (const row of rows) if (!seen.has(row.id)) { seen.add(row.id); items.push(this.normalizeDocument(row)); }
      if (items.length >= data.total || rows.length < 100) return items;
    }
    throw new Error('Document list exceeds the supported page limit.');
  }

  // Helper to normalize document response from backend
  private normalizeDocument(data: any): Document {
    const rawCapabilities = data.index_capabilities || data.indexCapabilities || {};
    const indexCapabilities = Object.fromEntries(
      Object.entries(rawCapabilities).map(([name, rawCapability]) => {
        const capability = (rawCapability || {}) as Record<string, any>;
        return [name, {
          status: capability.status || 'pending',
          modelName: capability.model_name || capability.modelName,
          itemCount: capability.item_count ?? capability.itemCount ?? 0,
          errorCode: capability.error_code || capability.errorCode,
          details: capability.details || capability.details_json || {},
        }];
      }),
    );
    return {
      id: data.id,
      workspaceId: data.workspace_id || data.workspaceId,
      name: data.title || data.name,
      originalName: data.original_name || data.originalName || data.title || data.name,
      mimeType: data.mime_type || data.mimeType || 'application/octet-stream',
      size: data.size || 0,
      status: data.status || 'pending',
      version: data.version || 1,
      createdAt: data.created_at || data.createdAt,
      updatedAt: data.updated_at || data.updatedAt,
      indexedAt: data.indexed_at || data.indexedAt,
      chunkCount: data.chunk_count || data.chunkCount,
      categoryId: data.category_id || data.categoryId,
      processingProgress: data.processing_progress || data.processingProgress || 0,
      indexCapabilities,
      processingStep: data.processing_step || data.processingStep,
      contentSummary: data.content_summary || data.contentSummary,
      title: data.title,
    };
  }

  async uploadDocument(workspaceId: string, file: File): Promise<Document> {
    const presignReq = {
      filename: file.name,
      size: file.size,
      mime_type: file.type || undefined,
    };

    interface PresignedResponse { document_id: string; upload_url: string; }
    let presigned: PresignedResponse;
    try {
      presigned = await this.request<PresignedResponse>(
        `/api/v1/workspaces/${workspaceId}/documents/presigned-upload`,
        { method: 'POST', body: JSON.stringify(presignReq) },
        true
      );
    } catch (error) {
      const fallbackStatuses = new Set([404, 405, 500, 502, 503, 504]);
      if (error instanceof ApiRequestError && !fallbackStatuses.has(error.status)) {
        throw error;
      }
      console.warn('Presigned upload is unavailable; using FormData:', error);
      return this._uploadViaFormData(workspaceId, file);
    }

    const discardPlaceholder = async () => {
      try {
        await this.request(`/api/v1/documents/${presigned.document_id}`, { method: 'DELETE' }, true);
      } catch (error) {
        console.warn('Could not discard presigned upload placeholder:', error);
      }
    };

    if (presigned.upload_url.startsWith('file://')) {
      await discardPlaceholder();
      return this._uploadViaFormData(workspaceId, file);
    }

    let uploadRes: Response;
    try {
      uploadRes = await fetch(presigned.upload_url, {
        method: 'PUT',
        body: file,
        headers: { 'Content-Type': file.type || 'application/octet-stream' },
      });
    } catch (error) {
      await discardPlaceholder();
      console.warn('Direct storage upload is unavailable; using FormData:', error);
      return this._uploadViaFormData(workspaceId, file);
    }

    if (!uploadRes.ok) {
      await discardPlaceholder();
      console.warn(`Direct storage upload failed (${uploadRes.status}); using FormData.`);
      return this._uploadViaFormData(workspaceId, file);
    }

    // Confirmation errors are authoritative business/server errors. Retrying the
    // same bytes through FormData would create a second upload attempt.
    const docData = await this.request<any>(
      `/api/v1/documents/${presigned.document_id}/presigned-confirm`,
      { method: 'POST' },
      true
    );
    return this.normalizeDocument(docData);
  }

  private async _uploadViaFormData(workspaceId: string, file: File): Promise<Document> {
    const formData = new FormData();
    formData.append('file', file);

    // Use fetch directly — this.request() forces Content-Type: application/json
    // which breaks multipart/form-data uploads
    const headers: Record<string, string> = {};
    if (this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`;
    }

    const response = await fetch(`${this.baseUrl}/api/v1/workspaces/${workspaceId}/documents/upload`, {
      method: 'POST',
      body: formData,
      headers,
    });

    if (!response.ok) {
      throw await this.parseError(response);
    }

    const docData = await response.json();
    return this.normalizeDocument(docData);
  }

  async uploadDocumentFromUrl(workspaceId: string, payload: { url: string; title?: string; sourceType?: 'web' | 'youtube' }): Promise<Document> {
    const data = await this.request<any>(
      `/api/v1/documents/upload-url?workspace_id=${encodeURIComponent(workspaceId)}`,
      {
        method: 'POST',
        body: JSON.stringify({
          url: payload.url,
          title: payload.title || undefined,
          source_type: payload.sourceType || 'web',
        }),
      },
      true
    );
    return this.normalizeDocument(data);
  }

  async getDocument(documentId: string): Promise<Document> {
    const data = await this.request<any>(`/api/v1/documents/${documentId}`, {}, true);
    return this.normalizeDocument(data);
  }

  async deleteDocument(documentId: string): Promise<void> {
    await this.request(`/api/v1/documents/${documentId}`, { method: 'DELETE' }, true);
  }

  async renameDocument(documentId: string, title: string): Promise<void> {
    await this.request(`/api/v1/documents/${documentId}/title`, { method: 'PATCH', body: JSON.stringify({ title }) }, true);
  }

  async reindexDocument(documentId: string): Promise<Job> {
    return this.request<Job>(`/api/v1/documents/${documentId}/reindex`, { method: 'POST' }, true);
  }

  async retryDocumentEnrichment(documentId: string): Promise<Job> {
    return this.request<Job>(`/api/v1/documents/${documentId}/retry-enrichment`, { method: 'POST' }, true);
  }

  async getDocumentVersions(documentId: string): Promise<DocumentVersion[]> {
    return this.request<DocumentVersion[]>(`/api/v1/documents/${documentId}/versions`, {}, true);
  }

  async getDocumentChunks(documentId: string): Promise<Chunk[]> {
    const data = await this.request<any[]>(`/api/v1/documents/${documentId}/chunks`, {}, true);
    return (data || []).map((chunk: any) => ({
      id: chunk.id,
      documentId: chunk.document_id || chunk.documentId || documentId,
      content: chunk.content || '',
      page: chunk.page_start ?? chunk.page ?? chunk.pageStart ?? undefined,
      pageEnd: chunk.page_end ?? chunk.pageEnd ?? undefined,
      bbox: chunk.bbox_json ?? chunk.bbox ?? null,
      section: chunk.section_title || chunk.section || undefined,
      score: chunk.score ?? undefined,
    }));
  }

  async archiveDocument(documentId: string): Promise<void> {
    await this.request(`/api/v1/documents/${documentId}/archive`, { method: 'POST' }, true);
  }

  async restoreDocument(documentId: string): Promise<void> {
    await this.request(`/api/v1/documents/${documentId}/restore`, { method: 'POST' }, true);
  }

  async getDocumentContent(documentId: string): Promise<string> {
    // Fetch full text from MinIO via the /text endpoint (no truncation)
    // Use markdown format for better rendering of DOCX/TXT files
    const fetchText = async (format: 'markdown' | 'text'): Promise<string | null> => {
      const doFetch = () => fetch(`${this.baseUrl}/api/v1/documents/${documentId}/text?format=${format}`, {
        headers: this.accessToken ? { 'Authorization': `Bearer ${this.accessToken}` } : {},
        cache: 'no-store',
      });

      let res = await doFetch();
      if (res.status === 401 && this.refreshToken) {
        const refreshed = await this.refreshAccessToken();
        if (refreshed) {
          res = await doFetch();
        }
      }

      return res.ok ? await res.text() : null;
    };

    const markdown = await fetchText('markdown');
    if (markdown !== null) return markdown;

    // Fallback: try plain text format
    const text = await fetchText('text');
    if (text !== null) return text;

    // Last fallback: concatenate chunks
    const chunks = await this.getDocumentChunks(documentId);
    return chunks.map(c => c.content).join('\n\n');
  }

  /**
   * Get the INLINE viewing URL for the original document file.
   * Uses mode=inline so the browser renders inside iframe.
   */
  getDocumentDownloadUrl(documentId: string): string {
    return `${this.baseUrl}/api/v1/documents/${documentId}/download?mode=inline`;
  }

  /**
   * Get the RAW viewing URL for the original document file (no mode forced).
   */
  getDocumentRawUrl(documentId: string): string {
    return `${this.baseUrl}/api/v1/documents/${documentId}/download`;
  }

  /**
   * Get the ATTACHMENT download URL for saving to disk.
   * Uses mode=attachment so the browser triggers "Save As" dialog.
   */
  getDocumentAttachmentUrl(documentId: string): string {
    return `${this.baseUrl}/api/v1/documents/${documentId}/download?mode=attachment`;
  }

  /**
   * Download the original document file as a Blob.
   */
  async downloadDocumentBlob(documentId: string, signal?: AbortSignal): Promise<{ blob: Blob; filename: string; mimeType: string }> {
    const doFetch = () => fetch(`${this.baseUrl}/api/v1/documents/${documentId}/download`, {
      headers: this.accessToken ? { 'Authorization': `Bearer ${this.accessToken}` } : {},
      signal,
    });

    let res = await doFetch();
    if (res.status === 401 && this.refreshToken) {
      const refreshed = await this.refreshAccessToken();
      if (refreshed) {
        res = await doFetch();
      }
    }
    if (!res.ok) throw new Error(`Download failed: ${res.status}`);
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition') || '';
    // Parse filename from Content-Disposition
    // Backend sends: filename*=utf-8''encoded_name
    let filename = 'document';
    const utf8Match = disposition.match(/filename\*=utf-8''(.+?)(?:;|$)/i);
    if (utf8Match) {
      try {
        filename = decodeURIComponent(utf8Match[1]);
      } catch {
        filename = utf8Match[1];
      }
    } else {
      const basicMatch = disposition.match(/filename="?(.+?)"?(?:;|$)/);
      if (basicMatch) filename = basicMatch[1];
    }
    const mimeType = res.headers.get('Content-Type') || 'application/octet-stream';
    return { blob, filename, mimeType };
  }

  // ==========================================================================
  // Chat Endpoints
  // ==========================================================================

  async getConversationsPage(
    workspaceId: string,
    includeArchived: boolean = false,
    limit: number = 100,
    offset: number = 0,
  ): Promise<ConversationPage> {
    const params = new URLSearchParams({
      include_archived: String(includeArchived),
      limit: String(limit),
      offset: String(offset),
    });
    const data = await this.request<{ items: ConversationApiPayload[]; total: number; limit: number; offset: number }>(
      `/api/v1/chat/workspaces/${workspaceId}/conversations?${params.toString()}`,
      {},
      true,
    );
    return {
      items: (data.items || []).map((item) => this.normalizeConversation(item)),
      total: Number(data.total) || 0,
      limit: Number(data.limit) || limit,
      offset: Number(data.offset) || offset,
    };
  }

  async getConversations(workspaceId: string, includeArchived: boolean = false): Promise<Conversation[]> {
    const page = await this.getConversationsPage(workspaceId, includeArchived, 100, 0);
    return page.items;
  }

  async getWorkspaceImages(workspaceId: string, conversationId?: string, agentId?: string): Promise<WorkspaceImage[]> {
    const params = new URLSearchParams();
    if (conversationId) params.set('conversation_id', conversationId);
    if (agentId) params.set('agent_id', agentId);
    const query = params.size ? `?${params}` : '';
    return await this.request<WorkspaceImage[]>(`/api/v1/chat/workspace/${workspaceId}/images${query}`, {}, true);
  }

  async createConversation(workspaceId: string, title?: string): Promise<Conversation> {
    const data = await this.request<ConversationApiPayload>(`/api/v1/chat/workspaces/${workspaceId}/conversations`, {
      method: 'POST',
      body: JSON.stringify({ title }),
    }, true);
    return this.normalizeConversation(data);
  }

  // Helper to normalize conversation response from backend
  private normalizeConversation(data: ConversationApiPayload): Conversation {
    return {
      id: data.id,
      workspaceId: data.workspace_id || data.workspaceId || '',
      title: data.title || 'New Conversation',
      createdAt: data.created_at || data.createdAt || '',
      updatedAt: data.updated_at || data.updatedAt || '',
      messageCount: data.message_count ?? data.messageCount ?? 0,
      isPinned: data.is_pinned ?? data.isPinned ?? false,
      isArchived: data.is_archived ?? data.isArchived ?? false,
      note: data.note ?? null,
    };
  }

  async getConversation(conversationId: string): Promise<Conversation> {
    const data = await this.request<ConversationApiPayload>(`/api/v1/chat/conversations/${conversationId}`, {}, true);
    return this.normalizeConversation(data);
  }

  async deleteConversation(conversationId: string): Promise<void> {
    await this.request(`/api/v1/chat/conversations/${conversationId}`, { method: 'DELETE' }, true);
  }

  async deleteConversations(conversationIds: string[]): Promise<{ deletedIds: string[]; deletedCount: number }> {
    const data = await this.request<{ deleted_ids: string[]; deleted_count: number }>('/api/v1/chat/conversations/bulk-delete', {
      method: 'POST',
      body: JSON.stringify({ conversation_ids: conversationIds }),
    }, true);
    return {
      deletedIds: data.deleted_ids || [],
      deletedCount: data.deleted_count || 0,
    };
  }

  async togglePinConversation(conversationId: string, isPinned: boolean): Promise<Conversation> {
    const data = await this.request<ConversationApiPayload>(`/api/v1/chat/conversations/${conversationId}/pin?is_pinned=${isPinned}`, {
      method: 'PUT',
    }, true);
    return this.normalizeConversation(data);
  }

  async toggleArchiveConversation(conversationId: string, isArchived: boolean): Promise<Conversation> {
    const data = await this.request<ConversationApiPayload>(`/api/v1/chat/conversations/${conversationId}/archive?is_archived=${isArchived}`, {
      method: 'PUT',
    }, true);
    return this.normalizeConversation(data);
  }

  async updateConversationNote(conversationId: string, note: string | null): Promise<Conversation> {
    const data = await this.request<ConversationApiPayload>(`/api/v1/chat/conversations/${conversationId}/note`, {
      method: 'PUT',
      body: JSON.stringify({ note }),
    }, true);
    return this.normalizeConversation(data);
  }

  async getMessages(conversationId: string, options: { includeCitations?: boolean } = {}): Promise<Message[]> {
    // Backend returns: { items: [...], conversation_id }
    const query = new URLSearchParams();
    if (options.includeCitations !== false) query.set('include_citations', 'true');
    const suffix = query.toString() ? `?${query.toString()}` : '';
    const data = await this.request<{ items: any[]; conversation_id: string }>(
      `/api/v1/chat/conversations/${conversationId}/messages${suffix}`,
      {},
      true
    );
    return (data.items || []).map(this.normalizeMessage);
  }

  /**
   * Lazy load citations for a specific message.
   * Use this when user clicks to expand message sources.
   */
  async getMessageCitations(messageId: string): Promise<Citation[]> {
    const data = await this.request<any[]>(`/api/v1/chat/messages/${messageId}/citations`, {}, true);
    return (data || []).map((c: any) => ({
      id: c.id,
      evidenceId: c.evidence_id || c.evidenceId,
      documentId: c.document_id || c.documentId,
      documentTitle: c.document_title || c.documentTitle || c.documentName || '',
      chunkId: c.chunk_id || c.chunkId,
      content: c.content || c.quote || '',
      quote: c.quote,
      page: c.page,
      pageEnd: c.page_end ?? c.pageEnd,
      provenance: c.provenance || [],
      score: c.relevance_score ?? c.relevanceScore ?? c.score,
      relevanceScore: c.relevance_score ?? c.relevanceScore ?? c.score,
      rawScore: c.raw_score ?? c.rawScore,
      scoreSource: c.score_source ?? c.scoreSource,
      displayIndex: c.display_index ?? c.displayIndex,
      modality: c.modality,
      locator: c.locator || {},
    }));
  }

  // Helper to normalize message response from backend
  private normalizeMessage(data: any): Message {
    const messageMetadata = data.message_metadata || data.messageMetadata || {};
    const metadataImages = messageMetadata.images || [];
    return {
      id: data.id,
      conversationId: data.conversation_id || data.conversationId,
      role: data.role,
      content: data.content,
      createdAt: data.created_at || data.createdAt,
      createdBy: data.created_by || data.createdBy,
      attachedImage: data.attached_image || data.attachedImage,
      // Preserve model and latency metadata for saved assistant messages.
      model: data.model,
      latencyMs: data.latency_ms || data.latencyMs,
      tokenUsage: data.prompt_tokens || data.completion_tokens ? {
        prompt: data.prompt_tokens || 0,
        completion: data.completion_tokens || 0,
      } : data.token_usage || data.tokenUsage,
      citations: (data.citations || []).map((c: any) => ({
        id: c.id,
        evidenceId: c.evidence_id || c.evidenceId,
        documentId: c.document_id || c.documentId,
        documentTitle: c.document_title || c.documentTitle || c.documentName || '',
        chunkId: c.chunk_id || c.chunkId,
        content: c.content || c.quote || '',
        quote: c.quote,
        page: c.page,
        pageEnd: c.page_end ?? c.pageEnd,
        provenance: c.provenance || [],
        score: c.relevance_score ?? c.relevanceScore ?? c.score,
        relevanceScore: c.relevance_score ?? c.relevanceScore ?? c.score,
        rawScore: c.raw_score ?? c.rawScore,
        scoreSource: c.score_source ?? c.scoreSource,
        displayIndex: c.display_index ?? c.displayIndex,
        modality: c.modality,
        locator: c.locator || {},
      })),
      contextStats: data.context_stats || data.contextStats,
      paragraphCitations: data.paragraph_citations || data.paragraphCitations,
      messageMetadata,
      mode: messageMetadata.mode || data.mode,
      quality: messageMetadata.quality || data.quality,
      qualityWarnings: messageMetadata.quality_warnings || data.quality_warnings || data.qualityWarnings,
      // Image generation support
      images: data.images || metadataImages,
      isImageResponse: data.is_image_response || data.isImageResponse || messageMetadata.is_image_response || false,
    };
  }

  async sendMessage(
    conversationId: string,
    content: string,
    options?: {
      model?: string;
      documentIds?: string[];
      hasImage?: boolean;
      imageData?: string;
      imageMimeType?: string;
      imageGenerationMode?: boolean;
      idempotencyKey?: string;
      sourceConstraint?: 'source_only';
      agentId?: string;
      agentRevision?: number;
    }
  ): Promise<{ userMessage: Message; assistantMessage: Message }> {
    // Backend returns: { user_message: {...}, assistant_message: {...} }
    const data = await this.request<any>(`/api/v1/chat/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify({
        content,
        model: options?.model,
        document_ids: options?.documentIds,
        has_image: options?.hasImage,
        image_generation_mode: options?.imageGenerationMode || false,
        idempotency_key: options?.idempotencyKey,
        source_constraint: options?.sourceConstraint,
        agent_id: options?.agentId,
        agent_revision: options?.agentRevision,
      }),
    }, true, 180000); // 180 seconds timeout for RAG queries (can be slow on first request)

    return {
      userMessage: this.normalizeMessage(data.user_message),
      assistantMessage: this.normalizeMessage(data.assistant_message),
    };
  }

  /**
   * Send message with SSE streaming for real-time token display.
   * Uses the /api/v1/chat/stream endpoint.
   */
  async sendMessageStream(
    conversationId: string,
    content: string,
    options: ChatStreamOptions & { workspaceId: string }
  ): Promise<void> {
    const url = `${this.baseUrl}/api/v1/chat/stream`;

    const response = await this.fetchWithAuthRetry(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream',
      },
      body: JSON.stringify({
        question: content,
        workspace_id: options.workspaceId,
        conversation_id: conversationId,
        model: options.model,
        document_ids: options.documentIds,
        has_image: options.hasImage || !!options.imageData,
        image_data: options.imageData,
        image_mime_type: options.imageMimeType || 'image/jpeg',
        image_generation_mode: options.imageGenerationMode || false,
        execution_mode: options.executionMode || 'auto',
        agent_variant: options.agentVariant || 'p3',
        max_agent_steps: options.maxAgentSteps,
        max_replans: options.maxReplans,
        approval_mode: options.approvalMode || 'auto',
        idempotency_key: options.idempotencyKey,
        source_constraint: options.sourceConstraint,
        web_research_id: options.webResearchId,
        agent_id: options.agentId,
        agent_revision: options.agentRevision,
      }),
      signal: options.signal,
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Stream failed: ${errorText}`);
    }

    await this.consumeChatStream(response, options);
  }

  async editMessageStream(
    conversationId: string,
    messageId: string,
    content: string,
    options: ChatStreamOptions = {}
  ): Promise<void> {
    const url = `${this.baseUrl}/api/v1/chat/conversations/${conversationId}/messages/${messageId}/edit`;

    const response = await this.fetchWithAuthRetry(url, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream',
      },
      body: JSON.stringify({
        content,
        model: options.model,
        document_ids: options.documentIds,
        has_image: options.hasImage || !!options.imageData,
        image_data: options.imageData,
        image_mime_type: options.imageMimeType || 'image/jpeg',
        image_generation_mode: options.imageGenerationMode || false,
        execution_mode: options.executionMode || 'auto',
        agent_variant: options.agentVariant || 'p3',
        max_agent_steps: options.maxAgentSteps,
        max_replans: options.maxReplans,
        approval_mode: options.approvalMode || 'auto',
        idempotency_key: options.idempotencyKey,
        source_constraint: options.sourceConstraint,
        agent_id: options.agentId,
        agent_revision: options.agentRevision,
      }),
      signal: options.signal,
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Edit stream failed: ${errorText}`);
    }

    await this.consumeChatStream(response, options);
  }

  private async consumeChatStream(response: Response, options: ChatStreamOptions): Promise<void> {
    const generation = sessionGeneration();
    const reader = response.body?.getReader();
    if (!reader) throw new Error('ReadableStream not supported');

    const decoder = new TextDecoder();
    let buffer = '';
    let currentEventType = '';
    let terminalError: Error | null = null;

    try {
      while (true) {
        const { done, value } = await reader.read();
        assertCurrentSession(generation);
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          // Track SSE event type
          if (line.startsWith('event:')) {
            currentEventType = line.slice(6).trim();
            continue;
          }

          if (line.startsWith('data:')) {
            const dataStr = line.slice(5).trim();
            if (!dataStr || dataStr === '{}') continue;

            try {
              const data = JSON.parse(dataStr);

              // Route based on event type (preferred) or data fields (fallback)
              switch (currentEventType) {
                case 'progress':
                  options.onProgress?.(data.step, data.progress, data.message);
                  break;
                case 'token':
                  options.onToken?.(data.content, data.index);
                  break;
                case 'metadata':
                  options.onMetadata?.({
                    ...data,
                    model: data.model,
                    provider: data.provider,
                    citations: data.citations?.map((c: any) => ({
                      id: c.id,
                      evidenceId: c.evidence_id || c.evidenceId,
                      chunkId: c.chunk_id || c.chunkId,
                      documentId: c.document_id || c.documentId,
                      documentTitle: c.document_title || c.documentTitle || '',
                      content: c.content || c.quote || '',
                      quote: c.quote || c.content,
                      page: c.page,
                      pageEnd: c.page_end ?? c.pageEnd,
                      provenance: c.provenance || [],
                      score: c.relevance_score ?? c.relevanceScore ?? c.score,
                      relevanceScore: c.relevance_score ?? c.relevanceScore ?? c.score,
                      rawScore: c.raw_score ?? c.rawScore,
                      scoreSource: c.score_source ?? c.scoreSource,
                      displayIndex: c.display_index ?? c.displayIndex,
                      modality: c.modality,
                      locator: c.locator || {},
                    })),
                    quality: data.quality,
                    quality_warnings: data.quality_warnings,
                    paragraph_citations: data.paragraph_citations,
                    images: data.images,
                    is_image_response: data.is_image_response,
                  });
                  break;
                case 'citations':
                  options.onCitations?.((data.citations || []).map((c: any) => ({
                    id: c.id,
                    evidenceId: c.evidence_id || c.evidenceId,
                    chunkId: c.chunk_id || c.chunkId,
                    documentId: c.document_id || c.documentId,
                    documentTitle: c.document_title || c.documentTitle || '',
                    content: c.content || c.quote || '',
                    quote: c.quote || c.content,
                    page: c.page,
                    pageEnd: c.page_end ?? c.pageEnd,
                    provenance: c.provenance || [],
                    score: c.relevance_score ?? c.relevanceScore ?? c.score,
                    relevanceScore: c.relevance_score ?? c.relevanceScore ?? c.score,
                    rawScore: c.raw_score ?? c.rawScore,
                    scoreSource: c.score_source ?? c.scoreSource,
                    displayIndex: c.display_index ?? c.displayIndex,
                    modality: c.modality,
                    locator: c.locator || {},
                  })));
                  break;
                case 'saved':
                  options.onSavedDetails?.(data);
                  options.onSaved?.(
                    data.message_id || data.messageId,
                    data.conversation_id || data.conversationId,
                    data.conversation_title || data.conversationTitle,
                    data.user_message_id || data.userMessageId,
                  );
                  break;
                case 'error':
                  options.onError?.(data.message, data.code);
                  terminalError = new Error(`[${data.code || 'CHAT_FAILED'}] ${data.message || 'Chat request failed'}`);
                  break;
                case 'done':
                  options.onDone?.(data.total_time_ms);
                  break;
                case 'quality_warning':
                  options.onQualityWarning?.(data);
                  break;
                case 'replace_response':
                  options.onReplaceResponse?.(data.content);
                  break;
                case 'run_started':
                case 'resume_queued':
                case 'run_resumed':
                case 'step_started':
                case 'agent_message':
                case 'agent_activity':
                case 'evidence_found':
                case 'learning_decision':
                case 'approval_required':
                case 'approval_resolved':
                case 'verification':
                case 'replanned':
                case 'completed':
                case 'failed':
                  options.onAgentEvent?.(data as AgentEventEnvelope);
                  break;
                default:
                  // Fallback: detect by data fields (backward compat)
                  if (data.step !== undefined && data.progress !== undefined) {
                    options.onProgress?.(data.step, data.progress, data.message);
                  } else if (data.content !== undefined && data.index !== undefined) {
                    options.onToken?.(data.content, data.index);
                  } else if (data.model !== undefined || data.provider !== undefined || data.citations !== undefined) {
                    options.onMetadata?.({
                      ...data,
                      model: data.model,
                      provider: data.provider,
                      citations: data.citations?.map((c: any) => ({
                        id: c.id,
                        evidenceId: c.evidence_id || c.evidenceId,
                        chunkId: c.chunk_id || c.chunkId,
                        documentId: c.document_id || c.documentId,
                        documentTitle: c.document_title || c.documentTitle || '',
                        content: c.content || c.quote || '',
                        quote: c.quote || c.content,
                        page: c.page,
                        pageEnd: c.page_end ?? c.pageEnd,
                        provenance: c.provenance || [],
                        score: c.relevance_score ?? c.relevanceScore ?? c.score,
                        relevanceScore: c.relevance_score ?? c.relevanceScore ?? c.score,
                        rawScore: c.raw_score ?? c.rawScore,
                        scoreSource: c.score_source ?? c.scoreSource,
                        displayIndex: c.display_index ?? c.displayIndex,
                        modality: c.modality,
                        locator: c.locator || {},
                      })),
                      quality: data.quality,
                      quality_warnings: data.quality_warnings,
                      paragraph_citations: data.paragraph_citations,
                      images: data.images,
                      is_image_response: data.is_image_response,
                    });
                  } else if (data.message !== undefined && data.code !== undefined) {
                    options.onError?.(data.message, data.code);
                    terminalError = new Error(`[${data.code || 'CHAT_FAILED'}] ${data.message || 'Chat request failed'}`);
                  } else if (data.total_time_ms !== undefined) {
                    options.onDone?.(data.total_time_ms);
                  }
                  break;
              }

              // Reset event type after processing
              currentEventType = '';
            } catch (e) {
              console.warn('Failed to parse SSE data:', dataStr, e);
            }
            if (terminalError) {
              await reader.cancel();
              throw terminalError;
            }
          }
        }
      }
    } finally {
      reader.releaseLock();
    }
  }

  async getAgentRun(runId: string): Promise<AgentRun> {
    return this.request<AgentRun>(`/api/v1/agent-runs/${runId}`, {}, true);
  }

  async listConversationAgentRuns(conversationId: string): Promise<AgentRunControl[]> {
    const query = new URLSearchParams({ conversation_id: conversationId });
    return this.request<AgentRunControl[]>(`/api/v1/agent-runs?${query}`, {}, true);
  }

  async stopAgentRun(runId: string): Promise<AgentEventEnvelope> {
    return this.request<AgentEventEnvelope>(`/api/v1/agent-runs/${runId}/stop`, { method: 'POST' }, true);
  }

  async getAgentRunSteps(runId: string): Promise<AgentStep[]> {
    return this.request<AgentStep[]>(`/api/v1/agent-runs/${runId}/steps`, {}, true);
  }

  async getAgentRunEvents(
    runId: string,
    afterSequence = 0,
  ): Promise<{ items: AgentEventEnvelope[]; next_sequence: number }> {
    const query = new URLSearchParams({ after_sequence: String(afterSequence) });
    return this.request<{ items: AgentEventEnvelope[]; next_sequence: number }>(
      `/api/v1/agent-runs/${runId}/events?${query.toString()}`,
      {},
      true,
    );
  }

  async getAgentRunApprovals(runId: string): Promise<HumanApproval[]> {
    return this.request<HumanApproval[]>(
      `/api/v1/agent-runs/${runId}/approvals`,
      {},
      true,
    );
  }

  async resolveAgentApproval(
    runId: string,
    approvalId: string,
    action: 'approve' | 'reject',
  ): Promise<HumanApproval> {
    return this.request<HumanApproval>(
      `/api/v1/agent-runs/${runId}/approvals/${approvalId}`,
      {
        method: 'POST',
        body: JSON.stringify({ action }),
      },
      true,
    );
  }

  // ==========================================================================
  // Study Practice Endpoints
  // ==========================================================================

  private normalizeStudyChunk(chunk: any): StudySourceChunk {
    return {
      chunkId: chunk.chunk_id || chunk.chunkId,
      documentId: chunk.document_id || chunk.documentId,
      documentTitle: chunk.document_title || chunk.documentTitle || 'Document',
      content: chunk.content || '',
      page: chunk.page ?? undefined,
      chunkIndex: chunk.chunk_index ?? chunk.chunkIndex,
      score: chunk.score ?? undefined,
      scoreSource: chunk.score_source ?? chunk.scoreSource ?? undefined,
    };
  }

  private normalizeStudyTransformationRun(item: any): StudyTransformationRun {
    return {
      id: item.id,
      workspaceId: item.workspace_id || item.workspaceId,
      artifactType: item.artifact_type || item.artifactType,
      title: item.title || 'Transformation',
      status: item.status || 'QUEUED',
      stage: item.stage || 'queued',
      progress: Number(item.progress || 0),
      error: item.error || undefined,
      traceId: item.trace_id || item.traceId || '',
      attempt: Number(item.attempt || 0),
      maxAttempts: Number(item.max_attempts || item.maxAttempts || 2),
      result: item.result || {},
      quality: item.quality || {},
      createdAt: item.created_at || item.createdAt,
      updatedAt: item.updated_at || item.updatedAt,
      startedAt: item.started_at || item.startedAt,
      finishedAt: item.finished_at || item.finishedAt,
    };
  }

  private normalizeQuizSet(item: any): StudyQuizSet {
    return {
      id: item.id,
      workspaceId: item.workspace_id || item.workspaceId,
      title: item.title,
      sourceMode: item.source_mode || item.sourceMode || 'manual',
      documentIds: item.document_ids || item.documentIds || [],
      questions: (item.questions || []).map((q: any) => ({
        id: q.id,
        question: q.question,
        options: q.options || [],
        correctIndex: q.correct_index ?? q.correctIndex ?? 0,
        explanation: q.explanation || '',
        difficulty: q.difficulty || 'medium',
        skill: q.skill || 'Hiểu',
        sourceHint: q.source_hint || q.sourceHint || '',
      })),
      sourceChunks: (item.source_chunks || item.sourceChunks || []).map((chunk: any) => this.normalizeStudyChunk(chunk)),
      bestScore: item.best_score ?? item.bestScore,
      lastScore: item.last_score ?? item.lastScore,
      lastTotal: item.last_total ?? item.lastTotal,
      meta: item.meta || {},
      createdAt: item.created_at || item.createdAt,
      updatedAt: item.updated_at || item.updatedAt,
    };
  }

  private normalizeFlashcardDeck(item: any): StudyFlashcardDeck {
    return {
      id: item.id,
      workspaceId: item.workspace_id || item.workspaceId,
      title: item.title,
      sourceMode: item.source_mode || item.sourceMode || 'manual',
      documentIds: item.document_ids || item.documentIds || [],
      cards: (item.cards || []).map((card: any) => ({
        id: card.id,
        front: card.front || '',
        back: card.back || '',
        source: card.source || '',
        status: card.status,
        reviewCount: card.review_count ?? card.reviewCount ?? 0,
        intervalDays: card.interval_days ?? card.intervalDays ?? 0,
        lastReviewedAt: card.last_reviewed_at || card.lastReviewedAt,
        nextReviewAt: card.next_review_at || card.nextReviewAt,
      })),
      sourceChunks: (item.source_chunks || item.sourceChunks || []).map((chunk: any) => this.normalizeStudyChunk(chunk)),
      meta: item.meta || {},
      createdAt: item.created_at || item.createdAt,
      updatedAt: item.updated_at || item.updatedAt,
    };
  }

  private normalizeStudyArtifact(item: any): StudyArtifact {
    return {
      id: item.id,
      workspaceId: item.workspace_id || item.workspaceId,
      title: item.title || 'Study artifact',
      artifactType: item.artifact_type || item.artifactType || 'artifact',
      contentMarkdown: item.content_markdown || item.contentMarkdown || '',
      sourceMode: item.source_mode || item.sourceMode || 'manual',
      documentIds: item.document_ids || item.documentIds || [],
      sourceChunks: (item.source_chunks || item.sourceChunks || []).map((chunk: any) => this.normalizeStudyChunk(chunk)),
      meta: item.meta || {},
      createdAt: item.created_at || item.createdAt,
      updatedAt: item.updated_at || item.updatedAt,
    };
  }

  private studyPayload(payload: CreateStudyPracticePayload): Record<string, any> {
    return {
      workspace_id: payload.workspaceId,
      title: payload.title || undefined,
      source_text: payload.sourceText || undefined,
      topic: payload.topic || undefined,
      instruction: payload.instruction || undefined,
      count: payload.count,
      document_ids: payload.documentIds || undefined,
      model: payload.model || undefined,
    };
  }

  async listStudyQuizzes(workspaceId: string): Promise<StudyQuizSet[]> {
    const data = await this.request<any>(`/api/v1/study/quizzes?workspace_id=${encodeURIComponent(workspaceId)}`, {}, true);
    return (data.items || []).map((item: any) => this.normalizeQuizSet(item));
  }

  async createStudyQuiz(payload: CreateStudyPracticePayload): Promise<StudyQuizSet> {
    const data = await this.request<any>('/api/v1/study/quizzes', {
      method: 'POST',
      body: JSON.stringify(this.studyPayload(payload)),
    }, true, 120000);
    return this.normalizeQuizSet(data);
  }

  async recordStudyQuizAttempt(
    quizId: string,
    answers: Array<number | null>,
    durationSeconds?: number,
    idempotencyKey: string = crypto.randomUUID(),
  ): Promise<StudyQuizSet> {
    const data = await this.request<any>(`/api/v1/study/quizzes/${quizId}/attempt`, {
      method: 'PATCH',
      body: JSON.stringify({
        answers,
        duration_seconds: durationSeconds,
        idempotency_key: idempotencyKey,
      }),
    }, true);
    return this.normalizeQuizSet(data);
  }

  async deleteStudyQuiz(quizId: string): Promise<void> {
    await this.request<void>(`/api/v1/study/quizzes/${quizId}`, { method: 'DELETE' }, true);
  }

  async listStudyFlashcards(workspaceId: string): Promise<StudyFlashcardDeck[]> {
    const data = await this.request<any>(`/api/v1/study/flashcards?workspace_id=${encodeURIComponent(workspaceId)}`, {}, true);
    return (data.items || []).map((item: any) => this.normalizeFlashcardDeck(item));
  }

  async createStudyFlashcards(payload: CreateStudyPracticePayload): Promise<StudyFlashcardDeck> {
    const data = await this.request<any>('/api/v1/study/flashcards', {
      method: 'POST',
      body: JSON.stringify(this.studyPayload(payload)),
    }, true, 120000);
    return this.normalizeFlashcardDeck(data);
  }

  async updateStudyFlashcardStatus(
    deckId: string,
    cardId: string,
    status: 'known' | 'review',
    idempotencyKey: string = crypto.randomUUID(),
  ): Promise<StudyFlashcardDeck> {
    const data = await this.request<any>(`/api/v1/study/flashcards/${deckId}/cards/${cardId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status, idempotency_key: idempotencyKey }),
    }, true);
    return this.normalizeFlashcardDeck(data);
  }

  async resetStudyFlashcards(deckId: string): Promise<StudyFlashcardDeck> {
    const data = await this.request<any>(`/api/v1/study/flashcards/${deckId}/reset`, { method: 'PATCH' }, true);
    return this.normalizeFlashcardDeck(data);
  }

  async deleteStudyFlashcards(deckId: string): Promise<void> {
    await this.request<void>(`/api/v1/study/flashcards/${deckId}`, { method: 'DELETE' }, true);
  }

  async createStudyTransformationRun(
    payload: CreateStudyTransformationRunPayload
  ): Promise<StudyTransformationRun> {
    const data = await this.request<any>('/api/v1/study/runs', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: payload.workspaceId,
        artifact_type: payload.artifactType,
        title: payload.title,
        instruction: payload.instruction,
        source_text: payload.sourceText || undefined,
        document_ids: payload.documentIds || undefined,
        model: payload.model || undefined,
        count: payload.count,
        output_language: payload.outputLanguage || 'vi',
        multiple_choice_count: payload.multipleChoiceCount,
        essay_count: payload.essayCount,
        summary_level: payload.summaryLevel,
        idempotency_key: payload.idempotencyKey,
      }),
    }, true, 30000);
    return this.normalizeStudyTransformationRun(data);
  }

  async listStudyTransformationRuns(
    workspaceId: string,
    options: { activeOnly?: boolean; limit?: number } = {}
  ): Promise<StudyTransformationRun[]> {
    const query = new URLSearchParams({
      workspace_id: workspaceId,
      active_only: options.activeOnly ? 'true' : 'false',
      limit: String(options.limit || 30),
    });
    const data = await this.request<any>(`/api/v1/study/runs?${query}`, {}, true);
    return (data.items || []).map((item: any) => this.normalizeStudyTransformationRun(item));
  }

  async getStudyTransformationRun(runId: string): Promise<StudyTransformationRun> {
    const data = await this.request<any>(`/api/v1/study/runs/${runId}`, {}, true);
    return this.normalizeStudyTransformationRun(data);
  }

  async cancelStudyTransformationRun(runId: string): Promise<StudyTransformationRun> {
    const data = await this.request<any>(`/api/v1/study/runs/${runId}/cancel`, { method: 'POST' }, true);
    return this.normalizeStudyTransformationRun(data);
  }

  async retryStudyTransformationRun(runId: string): Promise<StudyTransformationRun> {
    const data = await this.request<any>(`/api/v1/study/runs/${runId}/retry`, { method: 'POST' }, true);
    return this.normalizeStudyTransformationRun(data);
  }

  async deleteStudyTransformationRun(runId: string): Promise<void> {
    await this.request<void>(`/api/v1/study/runs/${runId}`, { method: 'DELETE' }, true);
  }

  async listStudyArtifacts(workspaceId: string, artifactType?: string): Promise<StudyArtifact[]> {
    const query = new URLSearchParams();
    query.set('workspace_id', workspaceId);
    if (artifactType) query.set('artifact_type', artifactType);
    const data = await this.request<any>(`/api/v1/study/artifacts?${query.toString()}`, {}, true);
    return (data.items || []).map((item: any) => this.normalizeStudyArtifact(item));
  }

  async listStudyArtifactSummaries(
    workspaceId: string,
    limit: number = 100,
    offset: number = 0,
  ): Promise<{ items: StudyArtifactSummary[]; total: number }> {
    const query = new URLSearchParams({
      workspace_id: workspaceId,
      limit: String(limit),
      offset: String(offset),
    });
    const data = await this.request<any>(`/api/v1/study/artifact-summaries?${query.toString()}`, {}, true);
    return {
      items: (data.items || []).map((item: any) => ({
        id: item.id,
        workspaceId: item.workspace_id || item.workspaceId,
        title: item.title || 'Study artifact',
        artifactType: item.artifact_type || item.artifactType || 'artifact',
        createdAt: item.created_at || item.createdAt,
        updatedAt: item.updated_at || item.updatedAt,
        learningProgress: item.learning_progress || {},
        progressUpdatedAt: item.progress_updated_at,
        studyStatus: item.study_status || {},
      })),
      total: Number(data.total) || 0,
    };
  }

  async getStudyQuiz(quizId: string): Promise<StudyQuizSet> {
    const data = await this.request<any>(`/api/v1/study/quizzes/${quizId}`, {}, true);
    return this.normalizeQuizSet(data);
  }

  async getStudyFlashcards(deckId: string): Promise<StudyFlashcardDeck> {
    const data = await this.request<any>(`/api/v1/study/flashcards/${deckId}`, {}, true);
    return this.normalizeFlashcardDeck(data);
  }

  async getStudyArtifact(artifactId: string): Promise<StudyArtifact> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}`, {}, true);
    return this.normalizeStudyArtifact(data);
  }

  async createStudyArtifact(payload: CreateStudyArtifactPayload): Promise<StudyArtifact> {
    const data = await this.request<any>('/api/v1/study/artifacts', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: payload.workspaceId,
        artifact_type: payload.artifactType,
        title: payload.title,
        content_markdown: payload.contentMarkdown,
        source_mode: payload.sourceMode || 'manual',
        document_ids: payload.documentIds || undefined,
        source_chunks: payload.sourceChunks?.map((chunk) => ({
          chunk_id: chunk.chunkId,
          document_id: chunk.documentId,
          document_title: chunk.documentTitle,
          content: chunk.content,
          page: chunk.page,
          chunk_index: chunk.chunkIndex,
          score: chunk.score,
        })) || [],
        meta: payload.meta || {},
      }),
    }, true);
    return this.normalizeStudyArtifact(data);
  }

  async generateStudyArtifact(payload: GenerateStudyArtifactPayload): Promise<StudyArtifact> {
    const data = await this.request<any>('/api/v1/study/artifacts/generate', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: payload.workspaceId,
        artifact_type: payload.artifactType,
        title: payload.title,
        instruction: payload.instruction,
        source_text: payload.sourceText || undefined,
        document_ids: payload.documentIds || undefined,
        model: payload.model || undefined,
      }),
    }, true, payload.artifactType === 'five_min_lesson' ? 600000 : 120000);
    return this.normalizeStudyArtifact(data);
  }

  async deleteStudyArtifact(artifactId: string): Promise<void> {
    await this.request<void>(`/api/v1/study/artifacts/${artifactId}`, { method: 'DELETE' }, true);
  }

  async deleteStudyResults(
    workspaceId: string,
    items: Array<{ kind: 'run' | 'artifact' | 'quiz' | 'flashcards'; id: string }>
  ): Promise<{ deletedIds: string[]; deletedCount: number }> {
    const data = await this.request<{ deleted_ids: string[]; deleted_count: number }>('/api/v1/study/results/bulk-delete', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: workspaceId,
        items,
      }),
    }, true);
    return {
      deletedIds: data.deleted_ids || [],
      deletedCount: data.deleted_count || 0,
    };
  }

  private normalizeStudyArtifactExportStatus(data: any): StudyArtifactExportStatus {
    return {
      artifactId: data.artifact_id || data.artifactId,
      extension: data.extension || 'md',
      status: data.status || 'queued',
      progress: Number(data.progress || 0),
      stage: data.stage || 'queued',
      error: data.error || undefined,
      downloadReady: Boolean(data.download_ready ?? data.downloadReady),
    };
  }

  async prepareStudyArtifactExport(artifactId: string): Promise<StudyArtifactExportStatus> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}/export`, {
      method: 'POST',
    }, true);
    return this.normalizeStudyArtifactExportStatus(data);
  }

  async getStudyArtifactExportStatus(artifactId: string): Promise<StudyArtifactExportStatus> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}/export/status`, {}, true);
    return this.normalizeStudyArtifactExportStatus(data);
  }

  async downloadStudyArtifact(
    artifactId: string,
    onProgress?: (status: StudyArtifactExportStatus) => void,
  ): Promise<{ blob: Blob; filename: string; mimeType: string }> {
    let exportStatus = await this.prepareStudyArtifactExport(artifactId);
    onProgress?.(exportStatus);
    const deadline = Date.now() + 15 * 60 * 1000;
    while (!exportStatus.downloadReady && exportStatus.extension !== 'md') {
      if (exportStatus.status === 'failed') {
        throw new Error(exportStatus.error || 'Artifact export failed.');
      }
      if (Date.now() >= deadline) {
        throw new Error('Artifact export timed out. You can retry the download.');
      }
      await new Promise((resolve) => window.setTimeout(resolve, 1200));
      exportStatus = await this.getStudyArtifactExportStatus(artifactId);
      onProgress?.(exportStatus);
    }

    const doFetch = () => fetch(`${this.baseUrl}/api/v1/study/artifacts/${artifactId}/download`, {
      headers: this.accessToken ? { Authorization: `Bearer ${this.accessToken}` } : {},
    });
    let response = await doFetch();
    if (response.status === 401 && this.refreshToken) {
      const refreshed = await this.refreshAccessToken();
      if (refreshed) response = await doFetch();
    }
    if (!response.ok) {
      let message = `Không thể tải kết quả (${response.status}).`;
      try {
        const data = await response.json();
        message = data.detail || message;
      } catch {
        // Keep the stable fallback for non-JSON errors.
      }
      throw new Error(message);
    }
    const disposition = response.headers.get('Content-Disposition') || '';
    const utf8Match = disposition.match(/filename\*=utf-8''(.+?)(?:;|$)/i);
    const basicMatch = disposition.match(/filename="?(.+?)"?(?:;|$)/i);
    let filename = `study-artifact-${artifactId}`;
    if (utf8Match) {
      try {
        filename = decodeURIComponent(utf8Match[1]);
      } catch {
        filename = utf8Match[1];
      }
    } else if (basicMatch) {
      filename = basicMatch[1];
    }
    return {
      blob: await response.blob(),
      filename,
      mimeType: response.headers.get('Content-Type') || 'application/octet-stream',
    };
  }

  async updateStudyArtifactProgress(artifactId: string, progress: Record<string, any>): Promise<StudyArtifact> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}/progress`, {
      method: 'PATCH',
      body: JSON.stringify({ progress }),
    }, true);
    return this.normalizeStudyArtifact(data);
  }

  async getPersonalLearnerProfile(workspaceId: string): Promise<PersonalLearnerProfile> {
    return this.request<PersonalLearnerProfile>(`/api/v1/study/learner-profile?${new URLSearchParams({ workspace_id: workspaceId })}`, {}, true);
  }

  async markStudyArtifact(artifactId: string, status: 'in_progress' | 'completed'): Promise<StudyArtifact> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}/progress`, {
      method: 'PATCH', body: JSON.stringify({ study_status: status }),
    }, true);
    return this.normalizeStudyArtifact(data);
  }

  async generateStudyArtifactVisual(artifactId: string, sceneIndex: number, model?: string): Promise<StudyArtifactVisual> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}/visuals/${sceneIndex}`, {
      method: 'POST',
      body: JSON.stringify({ model: model || undefined }),
    }, true, 180000);
    return {
      sceneIndex: data.scene_index ?? sceneIndex,
      provider: data.provider || '',
      model: data.model || '',
      imagePath: data.image_path || '',
    };
  }

  async getStudyArtifactVisualBlobUrl(artifactId: string, sceneIndex: number): Promise<string> {
    const response = await fetch(`${this.baseUrl}/api/v1/study/artifacts/${artifactId}/visuals/${sceneIndex}`, {
      cache: 'no-store',
      headers: this.accessToken ? { Authorization: `Bearer ${this.accessToken}` } : {},
    });
    if (!response.ok) {
      let message = 'Không thể tải hình minh họa bài giảng.';
      try {
        const data = await response.json();
        message = data.detail || message;
      } catch {
        // Keep the stable user-facing error when the response is not JSON.
      }
      throw new Error(message);
    }
    return URL.createObjectURL(await response.blob());
  }

  async generateStudyArtifactShot(artifactId: string, sceneIndex: number, shotIndex: number): Promise<StudyArtifactVisual> {
    const data = await this.request<any>(`/api/v1/study/artifacts/${artifactId}/visuals/${sceneIndex}/shots/${shotIndex}`, {
      method: 'POST',
      body: JSON.stringify({}),
    }, true, 180000);
    return {
      sceneIndex: data.scene_index ?? sceneIndex,
      provider: data.provider || '',
      model: data.model || '',
      imagePath: data.image_path || '',
    };
  }

  async getStudyArtifactShotBlobUrl(artifactId: string, sceneIndex: number, shotIndex: number): Promise<string> {
    const response = await fetch(`${this.baseUrl}/api/v1/study/artifacts/${artifactId}/visuals/${sceneIndex}/shots/${shotIndex}`, {
      cache: 'no-store',
      headers: this.accessToken ? { Authorization: `Bearer ${this.accessToken}` } : {},
    });
    if (!response.ok) throw new Error('Could not load the lesson image.');
    return URL.createObjectURL(await response.blob());
  }

  async saveStudyOutputToNotebook(payload: SaveStudyOutputToNotebookPayload): Promise<{ saved: boolean; alreadySaved: boolean }> {
    const data = await this.request<any>('/api/v1/study/outputs/notebook', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: payload.workspaceId,
        output_kind: payload.outputKind,
        output_id: payload.outputId,
        title: payload.title,
        content: payload.content,
      }),
    }, true, 120000);
    return {
      saved: Boolean(data.saved),
      alreadySaved: Boolean(data.already_saved ?? data.alreadySaved),
    };
  }

  async getNotebookAssistantHistory(pageKey: string, workspaceId: string, signal?: AbortSignal, threadId?: string): Promise<NotebookAssistantHistory> {
    const generation = sessionGeneration();
    const query = new URLSearchParams({ workspace_id: workspaceId });
    if (threadId) query.set('thread_id', threadId);
    const response = await this.fetchWithAuthRetry(`${this.baseUrl}/api/v1/study/notebook-assistant/${encodeURIComponent(pageKey)}?${query}`, {
      method: 'GET', cache: 'no-store', signal,
    });
    if (!response.ok) throw await this.parseError(response);
    const data: unknown = await response.json();
    assertCurrentSession(generation);
    signal?.throwIfAborted();
    return parseNotebookAssistantHistory(data, pageKey);
  }

  async resetNotebookAssistantHistory(pageKey: string, workspaceId: string, expectedRevision: number, signal?: AbortSignal, threadId?: string): Promise<NotebookAssistantHistory> {
    if (!Number.isSafeInteger(expectedRevision) || expectedRevision < 0) throw new Error('Invalid notebook assistant revision.');
    const generation = sessionGeneration();
    const query = new URLSearchParams({ workspace_id: workspaceId, expected_revision: String(expectedRevision) });
    if (threadId) query.set('thread_id', threadId);
    const response = await this.fetchWithAuthRetry(`${this.baseUrl}/api/v1/study/notebook-assistant/${encodeURIComponent(pageKey)}?${query}`, {
      method: 'DELETE', cache: 'no-store', signal,
    });
    if (!response.ok) throw await this.parseError(response);
    const data: unknown = await response.json();
    assertCurrentSession(generation);
    signal?.throwIfAborted();
    return parseNotebookAssistantHistory(data, pageKey);
  }

  async streamNotebookAssistant(pageKey: string, payload: NotebookAssistantRequest, options: NotebookAssistantStreamOptions = {}): Promise<NotebookAssistantSaved> {
    const generation = sessionGeneration();
    const response = await this.fetchWithAuthRetry(`${this.baseUrl}/api/v1/study/notebook-assistant/${encodeURIComponent(pageKey)}/stream`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify(notebookAssistantRequest(payload)), signal: options.signal,
    });
    if (!response.ok) throw await this.parseError(response);
    let saved: NotebookAssistantSaved | null = null;
    let done = false;
    let failed = false;
    let content = '';
    await this.consumeChatStream(response, {
      ...options,
      onToken: (token, index) => { content += token; options.onToken?.(token, index); },
      onReplaceResponse: replacement => { content = replacement; options.onReplaceResponse?.(replacement); },
      onSaved: undefined,
      onSavedDetails: details => {
        if (isNotebookAssistantSaved(details, payload.expectedRevision)) { saved = details; options.onSaved?.(details); }
      },
      onError: (message, code) => { failed = true; options.onError?.(message, code); },
      onDone: time => { done = true; options.onDone?.(time); },
    });
    assertCurrentSession(generation);
    options.signal?.throwIfAborted();
    if (!notebookAssistantTurnComplete(content, saved, done, failed)) throw new Error('Notebook assistant stream interrupted or missing saved/done confirmation. Reload history before retrying.');
    return saved!;
  }

  async listNotebookThreads(pageKey: string, workspaceId: string, offset = 0, signal?: AbortSignal): Promise<{ page_key: string; items: NoteThread[]; next_offset: number | null }> {
    const query = new URLSearchParams({ workspace_id: workspaceId, offset: String(offset) });
    return this.notebookWorkspaceRequest(`${encodeURIComponent(pageKey)}/threads?${query}`, { signal });
  }

  async createNotebookThread(pageKey: string, workspaceId: string, idempotencyKey: string, title = '', signal?: AbortSignal): Promise<NoteThread> {
    return this.notebookWorkspaceRequest(`${encodeURIComponent(pageKey)}/threads`, { method: 'POST', signal,
      body: JSON.stringify({ workspace_id: workspaceId, idempotency_key: idempotencyKey, title }) });
  }

  async listNotebookProposals(pageKey: string, workspaceId: string, threadId?: string, offset = 0, signal?: AbortSignal): Promise<{ items: NoteProposal[]; next_offset: number | null }> {
    const query = new URLSearchParams({ workspace_id: workspaceId, offset: String(offset) });
    if (threadId) query.set('thread_id', threadId);
    return this.notebookWorkspaceRequest(`${encodeURIComponent(pageKey)}/proposals?${query}`, { signal });
  }

  async suggestNotebookEdit(pageKey: string, payload: { workspace_id: string; thread_id?: string; message_id: string; operation: NoteEditOperation;
    page_hash: string; start: number; end: number; idempotency_key: string; artifact_id?: string; artifact_kind?: 'quiz' | 'flashcards' | 'artifact' }, signal?: AbortSignal): Promise<NoteProposal> {
    return this.notebookWorkspaceRequest(`${encodeURIComponent(pageKey)}/proposals`, { method: 'POST', signal, body: JSON.stringify(payload) });
  }

  async resolveNotebookEdit(pageKey: string, proposalId: string, payload: { workspace_id: string; decision: 'accept' | 'reject'; expected_page_hash: string }, signal?: AbortSignal): Promise<{ proposal: NoteProposal; page_content?: string; page_hash?: string }> {
    return this.notebookWorkspaceRequest(`${encodeURIComponent(pageKey)}/proposals/${encodeURIComponent(proposalId)}/resolve`, { method: 'POST', signal, body: JSON.stringify(payload) });
  }

  private async notebookWorkspaceRequest<T>(path: string, options: RequestInit): Promise<T> {
    const generation = sessionGeneration();
    const response = await this.fetchWithAuthRetry(`${this.baseUrl}/api/v1/study/notebook-assistant/${path}`, {
      ...options, cache: 'no-store', headers: { 'Content-Type': 'application/json' },
    });
    if (!response.ok) throw await this.parseError(response);
    const data: T = await response.json();
    assertCurrentSession(generation);
    options.signal?.throwIfAborted();
    return data;
  }

  async aiEditStudyText(payload: StudyAIEditPayload): Promise<StudyAIEditResult> {
    const data = await this.request<any>('/api/v1/study/ai-edit', {
      method: 'POST',
      body: JSON.stringify({
        workspace_id: payload.workspaceId,
        instruction: payload.instruction,
        selected_text: payload.selectedText,
        full_text: payload.fullText,
        mode: payload.mode,
        model: payload.model,
      }),
    }, true, 120000);
    return {
      editedText: data.edited_text || data.editedText || '',
      provider: data.provider || '',
      modelUsed: data.model_used || data.modelUsed || '',
      mode: data.mode || payload.mode,
    };
  }

  // ==========================================================================
  // Job Endpoints
  // ==========================================================================

  async getJobs(params?: { type?: string; status?: string; limit?: number }): Promise<Job[]> {
    const query = new URLSearchParams();
    if (params?.type) query.set('type', params.type);
    if (params?.status) query.set('status', params.status);
    if (params?.limit) query.set('limit', params.limit.toString());
    const queryStr = query.toString();
    return this.request<Job[]>(`/api/v1/jobs${queryStr ? `?${queryStr}` : ''}`, {}, true);
  }

  async getJobById(jobId: string): Promise<Job> {
    return this.request<Job>(`/api/v1/jobs/${jobId}`, {}, true);
  }

  async cancelJob(jobId: string): Promise<void> {
    await this.request(`/api/v1/jobs/${jobId}/cancel`, { method: 'POST' }, true);
  }

  // ==========================================================================
  // Model Endpoints
  // ==========================================================================

  async getModels(refresh = false): Promise<AIModel[]> {
    const data = await this.request<{ models: any[]; total: number }>(`/api/v1/models${refresh ? '?refresh=true' : ''}`, {}, true);
    return (data.models || []).map((model: any) => ({
      id: model.id,
      displayId: model.display_id ?? model.id,
      upstreamId: model.upstream_id ?? model.id,
      isAlias: Boolean(model.is_alias ?? (model.upstream_id && model.upstream_id !== model.id)),
      name: model.name,
      provider: model.provider,
      type: model.type,
      available: Boolean(model.available),
      availabilityStatus: model.availability_status ?? model.availabilityStatus,
      accessStatus: model.access_status ?? model.accessStatus,
      catalogSource: model.catalog_source ?? model.catalogSource,
      quota: model.quota ?? undefined,
      quotaKind: model.quota_kind ?? undefined,
      remainingCredits: model.remaining_credits ?? undefined,
      priority: model.priority,
      description: model.description,
      recommendedFor: model.recommended_for ?? model.recommendedFor ?? [],
    }));
  }

  async getProviderHealth(): Promise<ProviderHealth[]> {
    // Backend returns: { providers: [...], cloudcode_details: ..., health_monitor: ..., timestamp: ... }
    const data = await this.request<{ providers: any[]; cloudcode_details?: any; health_monitor?: any }>('/api/v1/health/providers', {}, true);
    return (data.providers || []).map((p: any) => ({
      name: p.name,
      available: p.available,
      responseTimeMs: p.response_time_ms || p.responseTimeMs,
      quotaExceeded: p.quota_exceeded || p.quotaExceeded,
      lastCheck: p.last_check || p.lastCheck,
    }));
  }

  // ==========================================================================
  // Cloud Code Endpoints
  // ==========================================================================

  async getCloudCodeAccounts(): Promise<any[]> {
    const data = await this.request<any>('/api/v1/cloudcode/accounts', {}, true);
    if (Array.isArray(data)) return data;
    if (data && Array.isArray(data.accounts)) return data.accounts;
    if (data && Array.isArray(data.items)) return data.items;
    return [];
  }

  async getCloudCodeStatistics(): Promise<any> {
    // Backend returns: { total_accounts, available_accounts, total_requests, total_failures }
    const data = await this.request<any>('/api/v1/cloudcode/statistics', {}, true);
    return {
      totalAccounts: data.total_accounts || data.totalAccounts || 0,
      avgClaudeQuota: data.avg_claude_quota || data.avgClaudeQuota || 0,
      avgGeminiQuota: data.avg_gemini_quota || data.avgGeminiQuota || 0,
      avgGeminiImageQuota: data.avg_gemini_image_quota || data.avgGeminiImageQuota || 0,
      lowQuotaAccounts: data.low_quota_accounts || data.lowQuotaAccounts || 0,
    };
  }

  async refreshCloudCodeAccount(accountId: string): Promise<any> {
    return this.request<any>(`/api/v1/cloudcode/accounts/${accountId}/refresh`, { method: 'POST' }, true);
  }

  async refreshAllCloudCodeAccounts(): Promise<{ total: number; success: number; failed: number; results: Record<string, boolean> }> {
    return this.request<{ total: number; success: number; failed: number; results: Record<string, boolean> }>(
      '/api/v1/cloudcode/accounts/refresh-all',
      { method: 'POST' },
      true
    );
  }

  async addCloudCodeAccount(email: string, refreshToken: string): Promise<any> {
    return this.request<any>('/api/v1/cloudcode/accounts', {
      method: 'POST',
      body: JSON.stringify({ email, refresh_token: refreshToken }),
    }, true);
  }

  async removeCloudCodeAccount(accountId: string): Promise<void> {
    await this.request(`/api/v1/cloudcode/accounts/${accountId}`, { method: 'DELETE' }, true);
  }

  async setDefaultCloudCodeAccount(accountId: string): Promise<void> {
    await this.request(`/api/v1/cloudcode/accounts/${accountId}/default`, { method: 'POST' }, true);
  }

  async revokeCloudCodeSharing(accountId: string): Promise<void> {
    await this.request(`/api/v1/cloudcode/accounts/${accountId}/revoke-sharing`, { method: 'POST' }, true);
  }

  async getCloudCodeAccountDetails(accountId: string): Promise<any> {
    return this.request<any>(`/api/v1/cloudcode/accounts/${accountId}/details`, {}, true);
  }

  async startCloudCodeOAuth(): Promise<{ authUrl: string; sessionId: string }> {
    return this.request<{ authUrl: string; sessionId: string }>('/api/v1/cloudcode/oauth/start', { method: 'POST' }, true);
  }

  async checkCloudCodeOAuthStatus(sessionId: string): Promise<{ completed: boolean; success?: boolean; error?: string; account?: any }> {
    return this.request<{ completed: boolean; success?: boolean; error?: string; account?: any }>(`/api/v1/cloudcode/oauth/status/${sessionId}`, {}, true);
  }

  // ==========================================================================
  // API Keys Endpoints (for free providers)
  // ==========================================================================

  async getApiKeys(refresh = false): Promise<{ provider: string; hasKey: boolean; lastUpdated?: string; isValid?: boolean | null; status?: string; checkedAt?: string; accountId?: string }[]> {
    return this.request<any[]>(`/api/v1/apikeys${refresh ? '?refresh=true' : ''}`, {}, true);
  }

  async saveApiKey(provider: string, apiKey: string, accountId?: string): Promise<void> {
    await this.request('/api/v1/apikeys', {
      method: 'POST',
      body: JSON.stringify({ provider, api_key: apiKey, ...(accountId ? { account_id: accountId } : {}) }),
    }, true);
  }

  async deleteApiKey(provider: string): Promise<void> {
    await this.request(`/api/v1/apikeys/${provider}`, { method: 'DELETE' }, true);
  }

  async testApiKey(provider: string): Promise<{ valid: boolean | null; status: string; error?: string }> {
    return this.request<{ valid: boolean | null; status: string; error?: string }>(`/api/v1/apikeys/${provider}/test`, { method: 'POST' }, true);
  }

  // ==========================================================================
  // Analytics Endpoints
  // ==========================================================================

  async getUsageStats(params?: { startDate?: string; endDate?: string; workspaceId?: string }): Promise<UsageStats> {
    const query = new URLSearchParams();
    if (params?.startDate) query.set('start_date', params.startDate);
    if (params?.endDate) query.set('end_date', params.endDate);
    if (params?.workspaceId) query.set('workspace_id', params.workspaceId);
    const queryStr = query.toString();
    return this.request<UsageStats>(`/api/v1/analytics/usage${queryStr ? `?${queryStr}` : ''}`, {}, true);
  }

  async getDashboardStats(): Promise<any> {
    return this.request<any>('/api/v1/analytics/dashboard', {}, true);
  }
  // ==========================================================================
  // RAG Endpoints
  // ==========================================================================

  async ragIngest(docId?: string, jobId?: string): Promise<void> {
    const response = await fetch(`${this.baseUrl}/api/rag/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ docId, jobId }),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Network error' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }
  }

  async ragQuery(question: string, mode: string = 'hybrid', vlmEnhanced: boolean = true): Promise<{ answer: string; contexts: any[] }> {
    const response = await fetch(`${this.baseUrl}/api/rag/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, mode, vlmEnhanced }),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Network error' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }
    return response.json();
  }

  async checkHealth(): Promise<{ ok: boolean; version: string; parserDefault: string; enableRag: boolean; aiProviders?: any; cloudCode?: any }> {
    const response = await fetch(`${this.baseUrl}/api/health`, { signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error(`Health check failed: HTTP ${response.status}`);
    return response.json();
  }
  // ==========================================================================
  // Category Endpoints
  // ==========================================================================

  async getCategories(workspaceId: string): Promise<Category[]> {
    const data = await this.request<{ categories: any[]; total: number }>(
      `/api/v1/categories/${workspaceId}`, {}, true
    );
    return (data.categories || []).map(this.normalizeCategory);
  }

  private normalizeCategory(data: any): Category {
    return {
      id: data.id,
      workspaceId: data.workspace_id || data.workspaceId,
      name: data.name,
      slug: data.slug,
      description: data.description,
      contentSummary: data.content_summary || data.contentSummary,
      keywords: data.keywords || [],
      icon: data.icon,
      color: data.color,
      displayOrder: data.display_order || data.displayOrder || 0,
      isAutoGenerated: data.is_auto_generated ?? data.isAutoGenerated ?? true,
      documentCount: data.document_count || data.documentCount || 0,
    };
  }

  async createCategory(workspaceId: string, data: { name: string; description?: string; icon?: string; color?: string }): Promise<Category> {
    const result = await this.request<any>(`/api/v1/categories/${workspaceId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    }, true);
    return this.normalizeCategory(result);
  }

  async updateCategory(categoryId: string, data: { name?: string; description?: string; icon?: string; color?: string; displayOrder?: number }): Promise<Category> {
    const result = await this.request<any>(`/api/v1/categories/${categoryId}`, {
      method: 'PUT',
      body: JSON.stringify({
        name: data.name,
        description: data.description,
        icon: data.icon,
        color: data.color,
        display_order: data.displayOrder,
      }),
    }, true);
    return this.normalizeCategory(result);
  }

  async deleteCategory(categoryId: string): Promise<void> {
    await this.request(`/api/v1/categories/${categoryId}`, { method: 'DELETE' }, true);
  }

  async refreshCategorySummary(categoryId: string): Promise<{ summary: string }> {
    return this.request<{ summary: string }>(`/api/v1/categories/${categoryId}/refresh-summary`, { method: 'POST' }, true);
  }

  async categorizeDocument(documentId: string): Promise<{
    success?: boolean;
    pending?: boolean;
    message?: string;
    categoryId: string | null;
    categoryName: string | null;
    documentSummary?: string;
    mainHeadings?: string[]
  }> {
    const data = await this.request<any>(`/api/v1/categories/documents/${documentId}/categorize`, { method: 'POST' }, true);
    return {
      success: data.success,
      pending: data.pending,
      message: data.message,
      categoryId: data.category_id || data.categoryId || null,
      categoryName: data.category_name || data.categoryName || null,
      documentSummary: data.document_summary || data.documentSummary,
      mainHeadings: data.main_headings || data.mainHeadings,
    };
  }

  async setDocumentCategory(documentId: string, categoryId: string | null): Promise<void> {
    await this.request(`/api/v1/categories/documents/${documentId}/category`, {
      method: 'PUT',
      body: JSON.stringify({ category_id: categoryId }),
    }, true);
  }

  // ==========================================================================
  // Memori (Memory Management) Endpoints
  // ==========================================================================

  async listPendingMemoryFacts(params: {
    entityId: string;
    workspaceId: string;
    limit?: number;
  }): Promise<import('@/types/memori').PendingMemoryFact[]> {
    const query = new URLSearchParams({ workspace_id: params.workspaceId });
    if (params.limit) query.set('limit', String(params.limit));
    const data = await this.request<Array<Record<string, unknown>>>(
      `/api/v1/memori/pending-facts/${params.entityId}?${query}`,
      {},
      true,
    );
    return data.map((item) => ({
      id: Number(item.id),
      content: String(item.content || ''),
      contentVi: String(item.content_vi ?? item.contentVi ?? '') || undefined,
      contentEn: String(item.content_en ?? item.contentEn ?? '') || undefined,
      sourceLanguage: (item.source_language ?? item.sourceLanguage ?? undefined) as 'vi' | 'en' | undefined,
      importanceScore: Number(item.importance_score ?? item.importanceScore ?? 5),
      conversationId: String(item.conversation_id ?? item.conversationId ?? '') || undefined,
      createdAt: String(item.created_at ?? item.createdAt ?? '') || undefined,
    }));
  }

  async approvePendingMemoryFact(params: {
    entityId: string;
    workspaceId: string;
    candidateId: number;
    importanceScore: number;
  }): Promise<void> {
    const query = new URLSearchParams({ workspace_id: params.workspaceId });
    await this.request(
      `/api/v1/memori/pending-facts/${params.entityId}/${params.candidateId}/approve?${query}`,
      {
        method: 'POST',
        body: JSON.stringify({ importance_score: params.importanceScore }),
      },
      true,
    );
  }

  async rejectPendingMemoryFact(params: {
    entityId: string;
    workspaceId: string;
    candidateId: number;
  }): Promise<void> {
    const query = new URLSearchParams({ workspace_id: params.workspaceId });
    await this.request(
      `/api/v1/memori/pending-facts/${params.entityId}/${params.candidateId}?${query}`,
      { method: 'DELETE' },
      true,
    );
  }

  /**
   * List all facts for an entity (no semantic search)
   */
  async listFacts(params: {
    entityId: string;
    workspaceId: string;
    limit?: number;
    offset?: number;
    memoryType?: 'memory' | 'study';
  }): Promise<Array<{
    id: number;
    content: string;
    similarity: number;
    lexicalScore: number;
    rankScore: number;
    importanceScore: number;
    isPinned?: boolean;
    createdAt?: string;
    memoryType?: 'memory' | 'study';
    sourceType?: 'manual' | 'conversation' | 'study_note';
    contentVi?: string;
    contentEn?: string;
    sourceLanguage?: 'vi' | 'en';
  }>> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', params.workspaceId);
    if (params.limit) queryParams.set('limit', params.limit.toString());
    if (params.offset) queryParams.set('offset', params.offset.toString());
    if (params.memoryType) queryParams.set('memory_type', params.memoryType);

    const data = await this.request<any>(
      `/api/v1/memori/facts/${params.entityId}?${queryParams}`,
      { method: 'GET' },
      true
    );

    return (data || []).map((f: any) => ({
      id: f.id,
      content: f.content,
      similarity: f.similarity ?? 0,
      lexicalScore: f.lexical_score ?? f.lexicalScore ?? 0,
      rankScore: f.rank_score ?? f.rankScore ?? 0,
      importanceScore: f.importance_score ?? f.importanceScore ?? 1.0,
      isPinned: f.is_pinned ?? f.isPinned ?? false,
      createdAt: f.created_at ?? f.createdAt,
      memoryType: f.memory_type ?? f.memoryType ?? 'memory',
      sourceType: f.source_type ?? f.sourceType ?? 'manual',
      contentVi: f.content_vi ?? f.contentVi ?? undefined,
      contentEn: f.content_en ?? f.contentEn ?? undefined,
      sourceLanguage: f.source_language ?? f.sourceLanguage ?? undefined,
    }));
  }

  /**
   * Recall relevant facts for a query using semantic similarity
   */
  async recallFacts(params: {
    query: string;
    workspaceId: string;
    entityId?: string;
    conversationId?: string;
    limit?: number;
    memoryType?: 'memory' | 'study';
  }): Promise<{
    facts: Array<{
      id: number;
      content: string;
      similarity: number;
      lexicalScore: number;
      rankScore: number;
      importanceScore?: number;
      createdAt?: string;
      memoryType?: 'memory' | 'study';
      sourceType?: 'manual' | 'conversation' | 'study_note';
      contentVi?: string;
      contentEn?: string;
      sourceLanguage?: 'vi' | 'en';
    }>;
    query: string;
    totalFound: number;
  }> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', params.workspaceId);
    if (params.entityId) queryParams.set('entity_id', params.entityId);
    if (params.conversationId) queryParams.set('conversation_id', params.conversationId);
    if (params.memoryType) queryParams.set('memory_type', params.memoryType);

    const data = await this.request<any>(`/api/v1/memori/recall?${queryParams}`, {
      method: 'POST',
      body: JSON.stringify({
        query: params.query,
        limit: params.limit || 5,
      }),
    }, true);

    return {
      facts: (data.facts || []).map((f: any) => ({
        id: f.id,
        content: f.content,
        similarity: f.similarity ?? 0,
        lexicalScore: f.lexical_score ?? f.lexicalScore ?? 0,
        rankScore: f.rank_score ?? f.rankScore ?? 0,
        importanceScore: f.importance_score ?? f.importanceScore ?? 1.0,
        isPinned: f.is_pinned ?? f.isPinned ?? false,
        createdAt: f.created_at ?? f.createdAt,
        memoryType: f.memory_type ?? f.memoryType ?? 'memory',
        sourceType: f.source_type ?? f.sourceType ?? 'manual',
        contentVi: f.content_vi ?? f.contentVi ?? undefined,
        contentEn: f.content_en ?? f.contentEn ?? undefined,
        sourceLanguage: f.source_language ?? f.sourceLanguage ?? undefined,
      })),
      query: data.query,
      totalFound: data.total_found || data.totalFound || 0,
    };
  }

  /**
   * Add facts about an entity
   */
  async addFacts(params: {
    entityId: string;
    workspaceId: string;
    facts: Array<{ content: string; importanceScore?: number; memoryType?: 'memory' | 'study'; sourceType?: 'manual' | 'conversation' | 'study_note' }>;
    conversationId?: string;
  }): Promise<number[]> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', params.workspaceId);
    if (params.conversationId) queryParams.set('conversation_id', params.conversationId);

    return this.request<number[]>(`/api/v1/memori/facts/${params.entityId}?${queryParams}`, {
      method: 'POST',
      body: JSON.stringify(params.facts.map(f => ({
        content: f.content,
        importance_score: f.importanceScore ?? 1.0,
        memory_type: f.memoryType ?? 'memory',
        source_type: f.sourceType ?? 'manual',
      }))),
    }, true);
  }

  /**
   * Get knowledge graph for an entity
   */
  async getKnowledgeGraph(params: {
    entityId: string;
    workspaceId: string;
    limit?: number;
    memoryType?: 'memory' | 'study';
  }): Promise<Array<{
    subjectName: string;
    subjectType?: string;
    predicate: string;
    objectName: string;
    objectType?: string;
    memoryType?: 'memory' | 'study';
    sourceType?: 'manual' | 'conversation' | 'study_note';
  }>> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', params.workspaceId);
    if (params.limit) queryParams.set('limit', params.limit.toString());
    if (params.memoryType) queryParams.set('memory_type', params.memoryType);

    const data = await this.request<any[]>(`/api/v1/memori/knowledge-graph/${params.entityId}?${queryParams}`, {}, true);

    return (data || []).map((t: any) => ({
      subjectName: t.subject_name || t.subjectName,
      subjectType: t.subject_type || t.subjectType,
      predicate: t.predicate,
      objectName: t.object_name || t.objectName,
      objectType: t.object_type || t.objectType,
      memoryType: t.memory_type || t.memoryType || 'memory',
      sourceType: t.source_type || t.sourceType || 'manual',
    }));
  }

  /**
   * Get memory statistics for an entity
   */
  async getMemoryStats(params: {
    entityId: string;
    workspaceId: string;
    memoryType?: 'memory' | 'study';
    timezoneOffsetMinutes?: number;
  }): Promise<import('@/types/memori').MemoriStats> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', params.workspaceId);
    if (params.memoryType) queryParams.set('memory_type', params.memoryType);
    if (params.timezoneOffsetMinutes !== undefined) {
      queryParams.set('timezone_offset_minutes', params.timezoneOffsetMinutes.toString());
    }

    const data = await this.request<any>(`/api/v1/memori/stats/${params.entityId}?${queryParams}`, {}, true);

    return {
      entityId: data.entity_id || data.entityId,
      totalFacts: data.total_facts || data.totalFacts || 0,
      totalTriples: data.total_triples || data.totalTriples || 0,
      avgImportance: data.avg_importance || data.avgImportance || 0,
      memoryFacts: data.memory_facts || data.memoryFacts || 0,
      studyFacts: data.study_facts || data.studyFacts || 0,
      memoryTriples: data.memory_triples || data.memoryTriples || 0,
      studyTriples: data.study_triples || data.studyTriples || 0,
      manualMemoryFacts: data.manual_memory_facts || data.manualMemoryFacts || 0,
      conversationMemoryFacts: data.conversation_memory_facts || data.conversationMemoryFacts || 0,
      factsToday: data.facts_today || data.factsToday || 0,
      dailyActivity: (data.daily_activity || data.dailyActivity || []).map((item: any) => ({
        key: item.key,
        count: item.count || 0,
      })),
      hourlyActivity: (data.hourly_activity || data.hourlyActivity || []).map((item: any) => ({
        key: item.key,
        count: item.count || 0,
      })),
    };
  }

  /**
   * Update fact importance score (Memory Intelligence Layer)
   */
  async updateFactImportance(
    factId: number,
    importanceScore: number,
    workspaceId: string
  ): Promise<{ success: boolean; factId: number; importanceScore: number }> {
    const queryParams = new URLSearchParams();
    queryParams.set('importance_score', importanceScore.toString());
    queryParams.set('workspace_id', workspaceId); // Add workspaceId to query params

    const data = await this.request<{
      success: boolean;
      fact_id: number;
      factId?: number;
      importance_score: number;
      importanceScore?: number;
    }>(
      `/api/v1/memori/facts/${factId}/importance?${queryParams}`,
      { method: 'PATCH' },
      true
    );

    return {
      success: Boolean(data.success),
      factId: data.fact_id ?? data.factId,
      importanceScore: data.importance_score ?? data.importanceScore,
    };
  }

  /**
   * Pin or unpin a fact (Memory Intelligence Layer)
   */
  async pinFact(
    factId: number,
    pinned: boolean,
    workspaceId: string
  ): Promise<{ success: boolean; factId: number; pinned: boolean; importanceScore: number }> {
    const queryParams = new URLSearchParams();
    queryParams.set('pinned', pinned.toString());
    queryParams.set('workspace_id', workspaceId); // Add workspaceId to query params

    const data = await this.request<any>(
      `/api/v1/memori/facts/${factId}/pin?${queryParams}`,
      { method: 'POST' },
      true
    );

    return {
      success: Boolean(data.success),
      factId: data.fact_id ?? data.factId,
      pinned: Boolean(data.pinned),
      importanceScore: data.importance_score ?? data.importanceScore,
    };
  }

  async updateFactContent(
    factId: number,
    content: string,
    workspaceId: string,
    expectedContentHash?: string
  ): Promise<{ success: boolean; factId: number; content: string }> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', workspaceId);

    const data = await this.request<any>(
      `/api/v1/memori/facts/${factId}/content?${queryParams}`,
      {
        method: 'PATCH',
        body: JSON.stringify({ content, ...(expectedContentHash ? { expected_content_hash: expectedContentHash } : {}) }),
      },
      true
    );

    return {
      success: Boolean(data.success),
      factId: data.fact_id ?? data.factId,
      content: data.content,
    };
  }

  async deleteFact(factId: number, workspaceId: string): Promise<void> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', workspaceId);

    await this.request(
      `/api/v1/memori/facts/${factId}?${queryParams}`,
      { method: 'DELETE' },
      true
    );
  }

  async deleteFacts(factIds: number[], workspaceId: string): Promise<{ deletedIds: number[]; deletedCount: number }> {
    const queryParams = new URLSearchParams();
    queryParams.set('workspace_id', workspaceId);

    const data = await this.request<{ deleted_ids: number[]; deleted_count: number }>(
      `/api/v1/memori/facts/bulk-delete?${queryParams}`,
      {
        method: 'POST',
        body: JSON.stringify({ fact_ids: factIds }),
      },
      true
    );
    return {
      deletedIds: data.deleted_ids || [],
      deletedCount: data.deleted_count || 0,
    };
  }

  // ============================================================================
  // PROGRESSIVE DISCLOSURE SEARCH (Phase 2 & 6)
  // ============================================================================

  /**
   * Layer 1: Get compact search index
   */
  async searchIndex(params: {
    query: string;
    workspaceId: string;
    limit?: number;
  }): Promise<Array<{
    id: string;
    document_id: string;
    document_title: string;
    snippet: string;
    score?: number;
    rerank_score?: number;
    page_start?: number;
    created_at: string;
  }>> {
    const queryParams = new URLSearchParams();
    queryParams.set('query', params.query);
    queryParams.set('workspace_id', params.workspaceId);
    if (params.limit) queryParams.set('limit', params.limit.toString());

    return this.request(
      `/api/v1/search/index?${queryParams}`,
      { method: 'GET' },
      true
    );
  }

  /**
   * Search chat messages across all conversations in a workspace
   */
  async searchChatHistory(params: {
    query: string;
    workspaceId: string;
    limit?: number;
  }): Promise<Array<{
    id: string;
    conversation_id: string;
    conversation_title: string;
    role: string;
    content: string;
    created_at: string;
  }>> {
    const queryParams = new URLSearchParams();
    queryParams.set('query', params.query);
    if (params.limit) queryParams.set('limit', params.limit.toString());

    return this.request(
      `/api/v1/chat/workspaces/${params.workspaceId}/search-messages?${queryParams}`,
      { method: 'GET' },
      true
    );
  }

  /**
   * Layer 2: Get chronological timeline for a chunk
   */
  async getTimeline(params: {
    anchorId: string;
    depthBefore?: number;
    depthAfter?: number;
  }): Promise<Array<{
    chunk_id: string;
    document_title: string;
    snippet: string;
    page_start?: number;
    created_at: string;
    is_anchor: boolean;
  }>> {
    const queryParams = new URLSearchParams();
    queryParams.set('anchor_id', params.anchorId);
    if (params.depthBefore) queryParams.set('depth_before', params.depthBefore.toString());
    if (params.depthAfter) queryParams.set('depth_after', params.depthAfter.toString());

    return this.request(
      `/api/v1/search/timeline?${queryParams}`,
      { method: 'GET' },
      true
    );
  }

  /**
   * Layer 3: Get full details for chunks
   */
  async getChunkDetails(chunkIds: string[]): Promise<Array<{
    id: string;
    document_id: string;
    document_title: string;
    content: string;
    page_start?: number;
    page_end?: number;
    section_title?: string;
    created_at: string;
  }>> {
    return this.request(
      `/api/v1/search/details`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ chunk_ids: chunkIds }),
      },
      true
    );
  }
}

// Global API client instance
export const apiClient = new ApiClient();

// ============================================================================
// Memori Memory Management Types
// ============================================================================

export interface MemoriFact {
  id: number;
  content: string;
  similarity: number;
  lexical_score: number;
  rank_score: number;
}

export interface MemoriTriple {
  subject_name: string;
  subject_type?: string;
  predicate: string;
  object_name: string;
  object_type?: string;
}

export interface MemoriRecallRequest {
  query: string;
  limit?: number;
}

export interface MemoriRecallResponse {
  facts: MemoriFact[];
  query: string;
  total_found: number;
}

export interface MemoriStatsResponse {
  entity_id: string;
  total_facts: number;
  total_triples: number;
  avg_importance: number;
}

// ============================================================================
// Memori Memory Management API Functions
// ============================================================================

/**
 * Recall relevant facts for a query using semantic similarity search.
 */
export async function recallFacts(
  workspaceId: string,
  request: MemoriRecallRequest,
  entityId?: string,
  conversationId?: string
): Promise<MemoriRecallResponse> {
  const query = new URLSearchParams();
  query.set('workspace_id', workspaceId);
  if (entityId) query.set('entity_id', entityId);
  if (conversationId) query.set('conversation_id', conversationId);

  return apiClient.request<MemoriRecallResponse>(
    `/api/v1/memori/recall?${query.toString()}`,
    {
      method: 'POST',
      body: JSON.stringify({
        query: request.query,
        limit: request.limit || 5,
      }),
    },
    true
  );
}

/**
 * Add facts about an entity with embeddings for semantic search.
 */
export async function addFacts(
  entityId: string,
  workspaceId: string,
  facts: { content: string; importance_score?: number }[],
  conversationId?: string
): Promise<number[]> {
  const query = new URLSearchParams();
  query.set('workspace_id', workspaceId);
  if (conversationId) query.set('conversation_id', conversationId);

  return apiClient.request<number[]>(
    `/api/v1/memori/facts/${entityId}?${query.toString()}`,
    {
      method: 'POST',
      body: JSON.stringify(facts),
    },
    true
  );
}

/**
 * Add semantic triples (knowledge graph relationships) for an entity.
 */
export async function addTriples(
  entityId: string,
  workspaceId: string,
  triples: MemoriTriple[],
  conversationId?: string
): Promise<number[]> {
  const query = new URLSearchParams();
  query.set('workspace_id', workspaceId);
  if (conversationId) query.set('conversation_id', conversationId);

  return apiClient.request<number[]>(
    `/api/v1/memori/triples/${entityId}?${query.toString()}`,
    {
      method: 'POST',
      body: JSON.stringify(triples),
    },
    true
  );
}

/**
 * Get knowledge graph (semantic triples) for an entity.
 */
export async function getKnowledgeGraph(
  entityId: string,
  workspaceId: string,
  limit?: number
): Promise<MemoriTriple[]> {
  const query = new URLSearchParams();
  query.set('workspace_id', workspaceId);
  if (limit) query.set('limit', limit.toString());

  return apiClient.request<MemoriTriple[]>(
    `/api/v1/memori/knowledge-graph/${entityId}?${query.toString()}`,
    {},
    true
  );
}

/**
 * Get memory statistics for an entity.
 */
export async function getMemoryStats(
  entityId: string,
  workspaceId: string
): Promise<MemoriStatsResponse> {
  const query = new URLSearchParams();
  query.set('workspace_id', workspaceId);

  return apiClient.request<MemoriStatsResponse>(
    `/api/v1/memori/stats/${entityId}?${query.toString()}`,
    {},
    true
  );
}

/**
 * Cleanup old/low-importance facts to prevent unbounded growth.
 */
export async function cleanupFacts(
  entityId: string,
  workspaceId: string,
  maxFacts?: number,
  minImportance?: number
): Promise<{ deleted_count: number }> {
  const query = new URLSearchParams();
  query.set('workspace_id', workspaceId);
  if (maxFacts) query.set('max_facts', maxFacts.toString());
  if (minImportance) query.set('min_importance', minImportance.toString());

  return apiClient.request<{ deleted_count: number }>(
    `/api/v1/memori/cleanup/${entityId}?${query.toString()}`,
    { method: 'DELETE' },
    true
  );
}
