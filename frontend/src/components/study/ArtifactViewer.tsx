import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import {
  AudioLines,
  ArrowRight,
  Brain,
  BookOpenCheck,
  CalendarDays,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  Clock3,
  Eye,
  EyeOff,
  FileText,
  GitCompare,
  GraduationCap,
  Highlighter,
  Lightbulb,
  ListChecks,
  LoaderCircle,
  Maximize2,
  Mic,
  Minimize2,
  PanelRightClose,
  PanelRightOpen,
  Pause,
  Play,
  RotateCcw,
  Save,
  Sparkles,
  Square,
  Tv,
  User,
  Volume2,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { apiClient, type StudySourceChunk } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import {
  analyzeSpeechLanguages,
  buildSpeechSegments,
  detectSpeechLanguage,
  loadSpeechVoices,
  selectSpeechPersona,
  selectSpeechPersonas,
  stripSpeechMarkdown,
} from '@/lib/multilingualSpeech';

type ArtifactLanguage = 'vi' | 'en';
const ArtifactLanguageContext = createContext<ArtifactLanguage>('vi');

function useArtifactTranslation() {
  const language = useContext(ArtifactLanguageContext);
  return useCallback((vi: string, en: string) => language === 'vi' ? vi : en, [language]);
}

export type ArtifactSection = {
  title: string;
  level?: number;
  body?: string;
  items?: string[];
};

export type ArtifactRenderPayload = {
  version?: number;
  kind?: string;
  title?: string;
  sections?: ArtifactSection[];
  nodes?: Array<{
    id: string;
    label: string;
    parent_id?: string | null;
    parentId?: string | null;
    depth?: number;
  }>;
  columns?: Array<{ id: string; title: string; cards: string[] }>;
  comparison?: {
    headers?: string[];
    rows?: Array<{ criterion: string; values: string[] }>;
    synthesis?: ArtifactSection[];
  };
  annotations?: Array<{
    id: string;
    title: string;
    excerpt?: string;
    label?: string;
    annotation?: string;
    significance?: string;
    question?: string;
    connection?: string;
  }>;
  chapters?: Array<{ title: string; text: string }>;
  podcast?: {
    speakers?: Array<{ slot: number; name: string; role?: string }>;
    turns?: Array<{ speaker: number; speaker_name?: string; segment?: string; text: string }>;
  };
  estimated_seconds?: number;
  estimatedSeconds?: number;
  steps?: Array<{ title: string; description?: string; tasks?: string[] }>;
  study_schedule?: {
    total_minutes?: number;
    days?: Array<{
      title: string;
      objective?: string;
      duration_minutes?: number;
      tasks?: Array<{ kind?: string; label?: string; text: string }>;
    }>;
  };
  exam_outline?: {
    total_weight?: number;
    topics?: Array<{
      title: string;
      priority?: string;
      weight_percent?: number;
      knowledge?: string;
      question_types?: string;
      common_errors?: string;
      review_method?: string;
      mastery_check?: string;
    }>;
  };
  lesson_video?: {
    total_seconds?: number;
    shot_counts?: number[];
    presenter?: { name?: string; style?: string };
    scenes?: Array<{
      number?: number;
      title: string;
      duration_seconds?: number;
      message?: string;
      bullets?: string[];
      narration?: string;
      visual_cue?: string;
    }>;
    slides?: Array<{
      number?: number;
      title: string;
      duration_seconds?: number;
      message?: string;
      bullets?: string[];
      narration?: string;
      visual_cue?: string;
    }>;
  };
  questions?: Array<{ question: string; hint?: string; goal?: string }>;
  explanations?: Array<{
    question: string;
    hint?: string;
    answer?: string;
    explanation?: string;
    example?: string;
    details?: string[];
  }>;
  exam?: {
    duration_minutes?: number;
    total_points?: number;
    instructions?: ArtifactSection[];
    questions?: Array<ArtifactSection | {
      id: string;
      number: number;
      type: 'multiple_choice' | 'essay';
      section?: string;
      title: string;
      prompt?: string;
      points?: number | null;
      options?: Array<{ key: string; text: string }>;
      correct_option?: string;
      explanation?: string;
    }>;
    answer_sections?: ArtifactSection[];
  };
  case?: {
    context?: ArtifactSection[];
    evidence?: ArtifactSection[];
    tasks?: ArtifactSection[];
    hints?: ArtifactSection[];
    rubric?: ArtifactSection[];
  };
};

export type ArtifactProgress = {
  completed_tasks?: Record<string, boolean>;
  mastered_topics?: Record<string, boolean>;
  remaining_seconds?: number;
  submitted?: boolean;
  answers?: Record<string, string>;
  submitted_at?: string;
  response?: string;
  checked_criteria?: Record<string, boolean>;
  visible_hints?: Record<string, boolean>;
  revealed_answers?: Record<string, boolean>;
  [key: string]: unknown;
};

type Props = {
  artifactId?: string;
  artifactType: string;
  outputLanguage?: 'vi' | 'en';
  title: string;
  content: string;
  payload?: ArtifactRenderPayload;
  sourceChunks?: StudySourceChunk[];
  showSources?: boolean;
  initialProgress?: ArtifactProgress;
  onProgress?: (progress: ArtifactProgress) => void | Promise<void>;
};

function PlaybackRatePopover({
  value,
  options,
  onChange,
  dark = false,
}: {
  value: number;
  options: number[];
  onChange: (value: number) => void;
  dark?: boolean;
}) {
  const tr = useArtifactTranslation();
  const [open, setOpen] = useState(false);
  const label = (rate: number) => `${rate === 1.08 ? '1.1' : rate}x`;

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          aria-label={tr('Tốc độ phát', 'Playback speed')}
          aria-expanded={open}
          className={`flex h-9 min-w-[68px] items-center justify-between gap-2 rounded-lg border px-2.5 text-sm font-semibold transition ${
            dark
              ? 'border-white/15 bg-white/[0.06] text-slate-100 hover:bg-white/10'
              : 'border-border bg-background text-foreground hover:bg-muted'
          }`}
        >
          <span>{label(value)}</span>
          <ChevronDown className="h-3.5 w-3.5 opacity-70" />
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" sideOffset={6} className="w-32 p-1.5">
        <p className="px-2 pb-1.5 pt-0.5 text-xs font-medium text-muted-foreground">{tr('Tốc độ phát', 'Playback speed')}</p>
        <div className="space-y-0.5">
          {options.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => {
                onChange(option);
                setOpen(false);
              }}
              className={`flex w-full items-center justify-between rounded-md px-2 py-1.5 text-sm transition ${
                option === value ? 'bg-primary/10 font-semibold text-primary' : 'hover:bg-muted'
              }`}
            >
              <span>{label(option)}</span>
              {option === value && <Check className="h-3.5 w-3.5" />}
            </button>
          ))}
        </div>
      </PopoverContent>
    </Popover>
  );
}

const cleanMarkdown = (text: string) =>
  (text || '')
    .replace(/```(?:markdown)?/gi, '')
    .replace(/```/g, '')
    .trim();

const plainText = (text: string) =>
  cleanMarkdown(text)
    .replace(/!\[[^\]]*]\([^)]*\)/g, '')
    .replace(/\[([^\]]+)]\([^)]*\)/g, '$1')
    .replace(/[#*_`|>-]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();

const isMarkdownTableDivider = (line: string) =>
  line.includes('-') && [...line].every((character) => '-:| \t'.includes(character));

const stripChecklistMarker = (text: string) =>
  (text || '')
    .replace(/^\s*(?:(?:[-*+]|\d+[.)])\s*)?(?:\[\s*[xX]?\s*\])?\s*/, '')
    .trim();

const splitPlanTaskText = (text: string) =>
  (text || '')
    .split(/\s*(?:•|\n+)\s*/)
    .map(stripChecklistMarker)
    .filter(Boolean);

const OUTLINE_LABEL_PREFIX = /^(?:Kiến thức cần làm chủ|Cần làm chủ|Dạng câu hỏi|Lỗi thường gặp|Cách ôn|Tự xác nhận)\s*:\s*/i;

const splitOutlineItems = (text: string) =>
  splitPlanTaskText(text)
    .map((item) => item.replace(OUTLINE_LABEL_PREFIX, '').trim())
    .filter((item) => /[\p{L}\p{N}]/u.test(item));

type PlanTask = { kind?: string; label?: string; text: string };

const PLAN_REFERENCE_HEADING = /^\(?\s*(?:Đáp án|Gợi ý)(?:\s+đối chiếu)?(?:\s+từ nguồn)?\s*:\s*(.*)$/i;

const normalizePlanTasks = (
  tasks: PlanTask[] = [],
  activityLabel = 'Activity',
  selfCheckLabel = 'Self-check',
) => {
  const normalized: PlanTask[] = [];
  let referenceLabel = '';
  let referenceParts: string[] = [];

  const flushReference = () => {
    if (referenceParts.length > 0) {
      normalized.push({
        kind: 'reference',
        label: referenceLabel || selfCheckLabel,
        text: referenceParts.join('\n'),
      });
    }
    referenceLabel = '';
    referenceParts = [];
  };

  tasks.forEach((task) => {
    const label = task.label || activityLabel;
    if (referenceLabel && label !== referenceLabel) flushReference();

    if (task.kind === 'reference') {
      flushReference();
      const referenceText = splitPlanTaskText(task.text).join('\n');
      if (referenceText) normalized.push({ ...task, label, text: referenceText });
      return;
    }

    splitPlanTaskText(task.text).forEach((text) => {
      const referenceHeading = text.match(PLAN_REFERENCE_HEADING);
      if (referenceHeading) {
        flushReference();
        referenceLabel = label;
        const headingRemainder = referenceHeading[1].replace(/\)\s*$/, '').trim();
        if (headingRemainder) referenceParts.push(headingRemainder);
        return;
      }
      if (referenceLabel === label) {
        const referenceLine = text.replace(/\)\s*$/, '').trim();
        if (referenceLine) referenceParts.push(referenceLine);
        return;
      }
      normalized.push({ ...task, label, text });
    });
  });
  flushReference();
  return normalized;
};

const groupPlanTasks = (tasks: PlanTask[] = [], activityLabel = 'Activity') => {
  const groups: Array<{
    label: string;
    items: Array<{ task: PlanTask; taskIndex: number }>;
    references: Array<{ task: PlanTask; taskIndex: number }>;
  }> = [];

  tasks.forEach((task, taskIndex) => {
    if (!task.text) return;
    const label = task.label || activityLabel;
    let group = groups.find((item) => item.label === label);
    if (!group) {
      group = { label, items: [], references: [] };
      groups.push(group);
    }
    if (task.kind === 'reference') {
      group.references.push({ task, taskIndex });
    } else {
      group.items.push({ task, taskIndex });
    }
  });

  return groups;
};

const parseSections = (content: string, fallbackTitle = 'Content'): ArtifactSection[] => {
  const sections: ArtifactSection[] = [];
  let current: ArtifactSection | null = null;
  const paragraphs: string[] = [];

  const flush = () => {
    const body = paragraphs.join(' ').trim();
    if (body) {
      if (!current) {
        current = { title: fallbackTitle, level: 2, body, items: [] };
        sections.push(current);
      } else {
        current.body = [current.body, body].filter(Boolean).join(' ');
      }
    }
    paragraphs.length = 0;
  };

  cleanMarkdown(content)
    .split('\n')
    .forEach((rawLine) => {
      const line = rawLine.trim();
      if (!line) {
        flush();
        return;
      }
      const heading = line.match(/^(#{1,6})\s+(.+)$/);
      if (heading) {
        flush();
        current = {
          title: heading[2].replace(/[*_`]/g, '').trim(),
          level: heading[1].length,
          body: '',
          items: [],
        };
        sections.push(current);
        return;
      }
      const bullet = line.match(/^(?:(?:[-*+]|\d+[.)])\s+(?:\[\s*[xX]?\s*\]\s*)?|\[\s*[xX]?\s*\]\s*)(.+)$/);
      if (bullet) {
        flush();
        if (!current) {
          current = { title: fallbackTitle, level: 2, body: '', items: [] };
          sections.push(current);
        }
        current.items = [...(current.items || []), bullet[1].replace(/[*_`]/g, '').trim()];
        return;
      }
      if (!isMarkdownTableDivider(line)) paragraphs.push(line.replace(/[*_`]/g, ''));
    });
  flush();
  return sections.length ? sections : [{ title: fallbackTitle, body: plainText(content), items: [] }];
};

const markdown = (content: string, className = '') => (
  <div
    className={`prose prose-sm max-w-none text-foreground dark:prose-invert prose-headings:text-foreground prose-p:text-muted-foreground prose-li:text-muted-foreground ${className}`}
  >
    <ReactMarkdown
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[[rehypeKatex, { trust: false }]]}
      components={{
        table: ({ children }) => (
          <div className="my-4 max-w-full overflow-x-auto rounded-xl border border-border bg-background shadow-sm">
            <table className="m-0 w-full min-w-[680px] border-collapse text-sm">{children}</table>
          </div>
        ),
        thead: ({ children }) => <thead className="bg-muted/70">{children}</thead>,
        tbody: ({ children }) => <tbody className="divide-y divide-border">{children}</tbody>,
        tr: ({ children }) => (
          <tr className="m-0 border-0 transition-colors even:bg-muted/20 hover:bg-primary/[0.04]">
            {children}
          </tr>
        ),
        th: ({ children }) => (
          <th className="m-0 border-b border-r border-border px-4 py-3 text-left align-top text-sm font-semibold leading-snug text-foreground last:border-r-0">
            {children}
          </th>
        ),
        td: ({ children }) => (
          <td className="m-0 border-r border-border px-4 py-3 align-top text-sm leading-relaxed text-muted-foreground last:border-r-0">
            {children}
          </td>
        ),
        blockquote: ({ children }) => (
          <blockquote className="my-4 border-l-4 border-primary/50 bg-primary/[0.05] py-2 pl-4 pr-3 italic text-foreground">
            {children}
          </blockquote>
        ),
        strong: ({ children }) => <strong className="font-semibold text-foreground">{children}</strong>,
        em: ({ children }) => <em className="italic text-foreground/80">{children}</em>,
        ul: ({ children }) => <ul className="my-3 list-disc space-y-1.5 pl-6">{children}</ul>,
        ol: ({ children }) => <ol className="my-3 list-decimal space-y-1.5 pl-6">{children}</ol>,
      }}
    >
      {cleanMarkdown(content)}
    </ReactMarkdown>
  </div>
);

const compactMarkdownContent = (content: string) =>
  cleanMarkdown(content)
    .replace(/^\s*[-*_]{3,}\s*$/gm, '')
    .trim();

const compactMarkdown = (content: string, className = '') => (
  <div className={`min-w-0 text-sm leading-relaxed text-muted-foreground ${className}`}>
    <ReactMarkdown
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[[rehypeKatex, { trust: false }]]}
      components={{
        p: ({ children }) => <p className="my-1 whitespace-pre-wrap first:mt-0 last:mb-0">{children}</p>,
        strong: ({ children }) => <strong className="font-semibold text-foreground">{children}</strong>,
        em: ({ children }) => <em className="italic text-foreground/80">{children}</em>,
        ul: ({ children }) => <ul className="my-1.5 list-disc space-y-1 pl-5">{children}</ul>,
        ol: ({ children }) => <ol className="my-1.5 list-decimal space-y-1 pl-5">{children}</ol>,
        li: ({ children }) => <li className="pl-0.5">{children}</li>,
        table: ({ children }) => (
          <div className="my-3 max-w-full overflow-x-auto rounded-lg border border-border bg-background">
            <table className="w-full min-w-[620px] border-collapse text-sm">{children}</table>
          </div>
        ),
        thead: ({ children }) => <thead className="bg-muted/70 text-foreground">{children}</thead>,
        tbody: ({ children }) => <tbody>{children}</tbody>,
        tr: ({ children }) => <tr className="border-b border-border last:border-b-0 even:bg-muted/20">{children}</tr>,
        th: ({ children }) => (
          <th className="border-r border-border px-3 py-2.5 text-left align-top font-semibold last:border-r-0">
            {children}
          </th>
        ),
        td: ({ children }) => (
          <td className="border-r border-border px-3 py-2.5 align-top leading-relaxed last:border-r-0">
            {children}
          </td>
        ),
        hr: () => null,
      }}
    >
      {compactMarkdownContent(content)}
    </ReactMarkdown>
  </div>
);

const inlineMarkdown = (content: string, className = '') => (
  <span className={className}>
    <ReactMarkdown
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[[rehypeKatex, { trust: false }]]}
      components={{
        p: ({ children }) => <>{children}</>,
        strong: ({ children }) => <strong className="font-semibold text-foreground">{children}</strong>,
        em: ({ children }) => <em className="italic text-foreground/80">{children}</em>,
      }}
    >
      {compactMarkdownContent(content)}
    </ReactMarkdown>
  </span>
);

const artifactSections = (
  content: string,
  payload?: ArtifactRenderPayload,
  fallbackTitle = 'Content',
) => payload?.sections?.length ? payload.sections : parseSections(content, fallbackTitle);

function SummaryView({ content }: Pick<Props, 'content'>) {
  const tr = useArtifactTranslation();
  const wordCount = plainText(content).split(/\s+/).filter(Boolean).length;
  return (
    <article className="overflow-hidden rounded-xl border border-border bg-card">
      <header className="flex items-center justify-between gap-3 border-b border-border bg-muted/25 px-5 py-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <FileText className="h-4 w-4" />
          </span>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold">{tr('Bản tóm tắt', 'Summary')}</h3>
          </div>
        </div>
        <span className="text-xs tabular-nums text-muted-foreground">{wordCount} {tr('từ', 'words')}</span>
      </header>
      {markdown(
        content,
        'px-6 py-5 prose-headings:mt-6 prose-headings:mb-2 prose-h2:border-b prose-h2:border-border prose-h2:pb-2 prose-h2:text-base prose-p:leading-7'
      )}
    </article>
  );
}

function StudyGuideView({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const sections = artifactSections(content, payload, tr('Nội dung', 'Content'));
  const [completed, setCompleted] = useState<Record<string, boolean>>({});
  const tasks = sections.flatMap((section, sectionIndex) =>
    (section.items || []).map((item, itemIndex) => ({
      key: `${sectionIndex}-${itemIndex}`,
      item,
    }))
  );
  const completedCount = tasks.filter((task) => completed[task.key]).length;
  const progress = tasks.length ? (completedCount / tasks.length) * 100 : 0;

  useEffect(() => setCompleted({}), [content]);

  return (
    <div className="space-y-3">
      <section className="rounded-xl border border-primary/20 bg-primary/[0.04] p-4">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <BookOpenCheck className="h-5 w-5 text-primary" />
            <div>
              <p className="text-sm font-semibold">{tr('Tiến độ sổ tay', 'Study guide progress')}</p>
              <p className="text-xs text-muted-foreground">{tr('Đánh dấu từng ý sau khi đã học hoặc tự kiểm tra.', 'Mark each item after studying or checking your understanding.')}</p>
            </div>
          </div>
          <span className="text-sm font-semibold text-primary">{completedCount}/{tasks.length}</span>
        </div>
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
          <div className="h-full rounded-full bg-primary transition-[width]" style={{ width: `${progress}%` }} />
        </div>
      </section>

      <div className="grid items-start gap-3 md:grid-cols-2">
        {sections.map((section, sectionIndex) => (
          <section key={`${section.title}-${sectionIndex}`} className="rounded-xl border border-border bg-card p-4">
            <div className="flex items-start gap-2.5">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-xs font-bold text-primary">
                {sectionIndex + 1}
              </span>
              <div className="min-w-0 flex-1">
                <h3 className="text-sm font-semibold">{section.title}</h3>
                {section.body && <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{section.body}</p>}
              </div>
            </div>
            {(section.items || []).length > 0 && (
              <div className="mt-3 space-y-1.5">
                {(section.items || []).map((item, itemIndex) => {
                  const key = `${sectionIndex}-${itemIndex}`;
                  const checked = Boolean(completed[key]);
                  return (
                    <button
                      key={`${item}-${itemIndex}`}
                      type="button"
                      onClick={() => setCompleted((value) => ({ ...value, [key]: !checked }))}
                      aria-pressed={checked}
                      className={`flex w-full items-start gap-2 rounded-lg border px-3 py-2 text-left text-sm transition ${
                        checked
                          ? 'border-emerald-500/30 bg-emerald-500/10 text-muted-foreground'
                          : 'border-border bg-background hover:border-primary/30 hover:bg-muted/60'
                      }`}
                    >
                      <span className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                        checked ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-muted-foreground/40'
                      }`}>
                        {checked && <Check className="h-3 w-3" />}
                      </span>
                      <span className={checked ? 'line-through decoration-muted-foreground/50' : ''}>
                        {item.replace(/^\[[ xX]\]\s*/, '')}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </section>
        ))}
      </div>
    </div>
  );
}

const markdownTableRowCount = (content: string) => {
  const lines = cleanMarkdown(content).split('\n').map((line) => line.trim()).filter(Boolean);
  const dividerIndex = lines.findIndex((line) => /^\|?\s*:?-{3,}/.test(line) && line.includes('|'));
  if (dividerIndex < 1) return 0;
  let count = 0;
  for (let index = dividerIndex + 1; index < lines.length && lines[index].includes('|'); index += 1) count += 1;
  return count;
};

function KeyConceptsView({ content }: Pick<Props, 'content'>) {
  const tr = useArtifactTranslation();
  const conceptCount = markdownTableRowCount(content);
  return (
    <div className="space-y-3">
      <section className="flex items-center justify-between gap-3 rounded-xl border border-primary/20 bg-primary/[0.04] px-4 py-3">
        <div className="flex items-center gap-2">
          <Brain className="h-5 w-5 text-primary" />
          <div>
            <p className="text-sm font-semibold">{tr('Bảng khái niệm', 'Concept table')}</p>
            <p className="text-xs text-muted-foreground">{tr('Định nghĩa, vai trò, ví dụ và mối liên hệ trong cùng một bảng.', 'Definitions, roles, examples, and connections in one table.')}</p>
          </div>
        </div>
        {conceptCount > 0 && (
          <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
            {conceptCount} {tr('khái niệm', 'concepts')}
          </span>
        )}
      </section>
      {markdown(content, 'rounded-xl border border-border bg-card px-4 py-1')}
    </div>
  );
}

function AudioLesson({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const script = useMemo(() => plainText(content), [content]);
  const speechSegments = useMemo(() => buildSpeechSegments(script), [script]);
  const chapters = payload?.chapters || [];
  const estimatedSeconds =
    payload?.estimated_seconds || payload?.estimatedSeconds || Math.max(15, Math.round(script.split(/\s+/).length / 2.4));
  const [state, setState] = useState<'idle' | 'playing' | 'paused'>('idle');
  const [progress, setProgress] = useState(0);
  const [rate, setRate] = useState(1.08);
  const [ratePopoverOpen, setRatePopoverOpen] = useState(false);
  const seekWasPlayingRef = useRef(false);
  const playbackTokenRef = useRef(0);

  useEffect(() => {
    return () => {
      playbackTokenRef.current += 1;
      window.speechSynthesis?.cancel();
    };
  }, []);

  const playFrom = async (startProgress: number) => {
    if (!('speechSynthesis' in window) || !script || !speechSegments.length) return;
    const playbackToken = ++playbackTokenRef.current;
    window.speechSynthesis.cancel();
    const voices = await loadSpeechVoices();
    if (playbackToken !== playbackTokenRef.current) return;
    const presenterVoice = selectSpeechPersona(voices, detectSpeechLanguage(script));
    const normalizedProgress = startProgress >= 99.5 ? 0 : Math.max(0, Math.min(100, startProgress));
    const requestedIndex = Math.min(script.length - 1, Math.floor((normalizedProgress / 100) * script.length));
    const initialSegmentIndex = Math.max(
      0,
      speechSegments.findIndex((segment) => requestedIndex < segment.end)
    );

    const speakSegment = (segmentIndex: number, offset = 0) => {
      if (playbackToken !== playbackTokenRef.current) return;
      const segment = speechSegments[segmentIndex];
      if (!segment) {
        setState('idle');
        setProgress(100);
        return;
      }

      const safeOffset = Math.max(0, Math.min(offset, segment.text.length - 1));
      const utterance = new SpeechSynthesisUtterance(segment.text.slice(safeOffset));
      utterance.lang = segment.language;
      utterance.rate = rate;
      utterance.pitch = 1.0;
      if (presenterVoice) utterance.voice = presenterVoice;
      utterance.onboundary = (event) => {
        if (playbackToken !== playbackTokenRef.current) return;
        const absoluteIndex = segment.start + safeOffset + Math.max(0, event.charIndex || 0);
        setProgress(Math.min(100, (absoluteIndex / script.length) * 100));
      };
      utterance.onend = () => {
        if (playbackToken !== playbackTokenRef.current) return;
        window.setTimeout(() => speakSegment(segmentIndex + 1), 20);
      };
      utterance.onerror = (event) => {
        if (playbackToken !== playbackTokenRef.current || event.error === 'canceled' || event.error === 'interrupted') return;
        setState('idle');
      };
      window.speechSynthesis.speak(utterance);
    };

    const initialSegment = speechSegments[initialSegmentIndex];
    const initialOffset = Math.max(0, requestedIndex - initialSegment.start);
    speakSegment(initialSegmentIndex, initialOffset);
    setProgress(normalizedProgress);
    setState('playing');
  };

  const start = () => {
    if (state === 'paused') {
      window.speechSynthesis.resume();
      setState('playing');
      return;
    }
    void playFrom(progress);
  };

  const pause = () => {
    window.speechSynthesis.pause();
    setState('paused');
  };

  const stop = () => {
    playbackTokenRef.current += 1;
    window.speechSynthesis.cancel();
    setState('idle');
    setProgress(0);
  };

  const seconds = Math.round((progress / 100) * estimatedSeconds);
  const formatDuration = (value: number) => `${Math.floor(value / 60)}:${String(value % 60).padStart(2, '0')}`;

  return (
    <div className="space-y-4">
      <section className="overflow-hidden rounded-xl border border-border bg-card">
        <div className="flex items-center gap-4 border-b border-border px-4 py-4">
          <button
            type="button"
            onClick={state === 'playing' ? pause : start}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground transition hover:bg-primary/90"
            aria-label={state === 'playing' ? tr('Tạm dừng', 'Pause') : tr('Phát bài giảng', 'Play lesson')}
          >
            {state === 'playing' ? <Pause className="h-5 w-5" /> : <Play className="ml-0.5 h-5 w-5" />}
          </button>
          <div className="min-w-0 flex-1">
            <div className="mb-2 flex h-10 items-end gap-1 overflow-hidden" aria-hidden="true">
              {Array.from({ length: 52 }, (_, index) => {
                const height = 8 + ((index * 17 + 11) % 28);
                const active = index / 51 <= progress / 100;
                return (
                  <span
                    key={index}
                    className={`w-1 flex-none rounded-full ${active ? 'bg-primary' : 'bg-muted-foreground/25'}`}
                    style={{ height }}
                  />
                );
              })}
            </div>
            <input
              type="range"
              min={0}
              max={100}
              step={0.1}
              value={progress}
              onPointerDown={() => {
                seekWasPlayingRef.current = state === 'playing';
                if (state !== 'idle') {
                  playbackTokenRef.current += 1;
                  window.speechSynthesis.cancel();
                  setState('idle');
                }
              }}
              onChange={(event) => setProgress(Number(event.target.value))}
              onPointerUp={(event) => {
                const nextProgress = Number(event.currentTarget.value);
                if (seekWasPlayingRef.current) void playFrom(nextProgress);
                seekWasPlayingRef.current = false;
              }}
              onKeyUp={(event) => {
                if (['ArrowLeft', 'ArrowRight', 'Home', 'End', 'PageUp', 'PageDown'].includes(event.key)) {
                  playbackTokenRef.current += 1;
                  window.speechSynthesis.cancel();
                  setState('idle');
                }
              }}
              className="h-2 w-full cursor-pointer appearance-none rounded-full bg-muted accent-primary"
              style={{
                background: `linear-gradient(to right, hsl(var(--primary)) 0%, hsl(var(--primary)) ${progress}%, hsl(var(--muted)) ${progress}%, hsl(var(--muted)) 100%)`,
              }}
              aria-label={tr('Tua bài giảng', 'Seek lesson')}
            />
            <div className="mt-1.5 flex justify-between text-xs text-muted-foreground">
              <span>{formatDuration(seconds)}</span>
              <span>{formatDuration(estimatedSeconds)}</span>
            </div>
          </div>
          <button
            type="button"
            onClick={stop}
            className="rounded-lg border border-border p-2 text-muted-foreground transition hover:bg-muted"
            aria-label={tr('Dừng và phát lại từ đầu', 'Stop and restart')}
          >
            {state === 'idle' ? <RotateCcw className="h-4 w-4" /> : <Square className="h-4 w-4" />}
          </button>
          <Popover open={ratePopoverOpen} onOpenChange={setRatePopoverOpen}>
            <PopoverTrigger asChild>
              <button
                type="button"
                className="flex items-center gap-1.5 rounded-lg border border-border px-2.5 py-2 text-sm font-medium text-foreground transition hover:bg-muted"
                aria-label={tr('Tốc độ đọc', 'Speech rate')}
                aria-expanded={ratePopoverOpen}
              >
                <Volume2 className="h-4 w-4 text-muted-foreground" />
                <span>{rate}x</span>
                <ChevronDown className="h-4 w-4 text-muted-foreground" />
              </button>
            </PopoverTrigger>
            <PopoverContent className="w-36 p-1.5" align="end">
              {[0.8, 1, 1.2, 1.5].map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => {
                    setRate(option);
                    if (state !== 'idle') stop();
                    setRatePopoverOpen(false);
                  }}
                  className={`flex w-full items-center justify-between rounded-md px-2.5 py-2 text-sm transition ${
                    rate === option ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                  }`}
                >
                  <span className="font-medium">{option}x</span>
                  {rate === option && <Check className="h-4 w-4" />}
                </button>
              ))}
            </PopoverContent>
          </Popover>
        </div>
        {chapters.length > 0 && (
          <div className="grid gap-px bg-border sm:grid-cols-2 lg:grid-cols-3">
            {chapters.slice(0, 6).map((chapter, index) => (
              <div key={`${chapter.title}-${index}`} className="bg-background p-3">
                <p className="text-xs font-semibold text-primary">{tr('Chương', 'Chapter')} {index + 1}</p>
                <p className="mt-1 line-clamp-2 text-sm font-medium">{chapter.title}</p>
              </div>
            ))}
          </div>
        )}
      </section>
      {markdown(content, 'rounded-xl border border-border bg-card p-4')}
    </div>
  );
}

function DialoguePodcast({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const payloadSpeakers = payload?.podcast?.speakers;
  const speakers = Array.isArray(payloadSpeakers) && payloadSpeakers.length >= 2 ? payloadSpeakers : [
    { slot: 0, name: tr('Giảng viên', 'Instructor'), role: tr('Giải thích và dẫn dắt', 'Explains and guides') },
    { slot: 1, name: tr('Người học', 'Learner'), role: tr('Đặt câu hỏi và phản biện', 'Asks questions and challenges ideas') },
  ];
  const payloadTurns = payload?.podcast?.turns;
  const turns = Array.isArray(payloadTurns)
    ? payloadTurns
        .filter((turn) => turn && typeof turn.text === 'string' && turn.text.trim())
        .map((turn) => ({ ...turn, speaker: Number(turn.speaker) === 1 ? 1 : 0, text: turn.text.trim() }))
    : [];
  const [activeTurn, setActiveTurn] = useState(0);
  const [state, setState] = useState<'idle' | 'playing' | 'paused'>('idle');
  const [playbackError, setPlaybackError] = useState('');
  const [rate, setRate] = useState(1.08);
  const [panelOpen, setPanelOpen] = useState(true);
  const playbackTokenRef = useRef(0);

  useEffect(() => () => {
    playbackTokenRef.current += 1;
    window.speechSynthesis?.cancel();
  }, []);

  const stop = (reset = true) => {
    playbackTokenRef.current += 1;
    window.speechSynthesis?.cancel();
    setState('idle');
    if (reset) setActiveTurn(0);
  };

  const playFromTurn = async (turnIndex: number) => {
    setPlaybackError('');
    if (!turns.length) {
      setPlaybackError(tr('Podcast chưa có lượt thoại hợp lệ. Hãy tạo lại nội dung để sửa kịch bản.', 'The podcast has no valid dialogue turns. Regenerate it to repair the script.'));
      return;
    }
    if (!('speechSynthesis' in window)) {
      setPlaybackError(tr('Trình duyệt này không hỗ trợ phát giọng nói. Bạn vẫn có thể đọc toàn bộ kịch bản.', 'This browser does not support speech playback. You can still read the full transcript.'));
      return;
    }
    const token = ++playbackTokenRef.current;
    window.speechSynthesis.cancel();
    const voices = await loadSpeechVoices();
    if (token !== playbackTokenRef.current) return;
    const podcastScript = turns.map((turn) => turn.text).join(' ');
    const languageAnalysis = analyzeSpeechLanguages(podcastScript);
    const podcastVoices = selectSpeechPersonas(
      voices,
      languageAnalysis.dominantLanguage,
      2,
      languageAnalysis.mixed
    );
    const queue: Array<{ utterance: SpeechSynthesisUtterance; turnIndex: number }> = [];

    turns.slice(Math.max(0, turnIndex)).forEach((turn, relativeIndex) => {
      const absoluteTurnIndex = Math.max(0, turnIndex) + relativeIndex;
      const personaVoice = podcastVoices[turn.speaker] || podcastVoices[0];
      const turnText = stripSpeechMarkdown(turn.text);
      if (!turnText) return;
      const utterance = new SpeechSynthesisUtterance(turnText);
      utterance.lang = personaVoice?.lang || detectSpeechLanguage(turnText);
      if (personaVoice) utterance.voice = personaVoice;
      utterance.pitch = 1;
      utterance.rate = rate;
      queue.push({ utterance, turnIndex: absoluteTurnIndex });
    });

    if (!queue.length) {
      setPlaybackError(tr('Podcast chưa có nội dung có thể phát.', 'The podcast has no playable content.'));
      return;
    }

    queue.forEach(({ utterance, turnIndex: queuedTurnIndex }, queueIndex) => {
      utterance.onstart = () => {
        if (token !== playbackTokenRef.current) return;
        setState('playing');
        setActiveTurn(queuedTurnIndex);
      };
      utterance.onend = () => {
        if (queueIndex === queue.length - 1 && token === playbackTokenRef.current) {
          setState('idle');
          setActiveTurn(Math.max(0, turns.length - 1));
        }
      };
      utterance.onerror = (event) => {
        if (event.error === 'canceled' || event.error === 'interrupted') return;
        setPlaybackError(tr('Một đoạn thoại không thể phát bằng giọng hệ thống; podcast vẫn tiếp tục với đoạn kế tiếp.', 'A dialogue turn could not be spoken by the system voice; playback will continue with the next turn.'));
        if (queueIndex === queue.length - 1 && token === playbackTokenRef.current) setState('idle');
      };
      window.speechSynthesis.speak(utterance);
    });

    setState('playing');
  };

  if (!turns.length) return <AudioLesson content={content} payload={payload} />;

  const progress = turns.length > 1 ? (activeTurn / (turns.length - 1)) * 100 : 0;
  const currentTurn = turns[activeTurn];
  const activeSpeakerSlot = currentTurn?.speaker || 0;
  const isInstructorActive = activeSpeakerSlot === 0;

  return (
    <div className="space-y-3">
      {playbackError && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-700 dark:text-amber-300">
          {playbackError}
        </div>
      )}

      <div className={`grid overflow-hidden transition-[grid-template-columns] duration-300 ${panelOpen ? 'gap-4 xl:grid-cols-[minmax(0,1fr)_320px]' : 'gap-0 xl:grid-cols-[minmax(0,1fr)_0px]'}`}>
          <div className="flex flex-col overflow-hidden rounded-2xl border border-border bg-card text-foreground shadow-lg">
            <div className="flex items-center justify-between gap-3 border-b border-border bg-muted/25 px-5 py-3">
              <div className="flex items-center gap-2">
                <span className="flex h-2.5 w-2.5 rounded-full bg-rose-500">
                  {state === 'playing' && <span className="h-2.5 w-2.5 animate-ping rounded-full bg-rose-400" />}
                </span>
                <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">{tr('Đang phát podcast', 'Podcast player')}</span>
              </div>
              <div className="ml-auto flex shrink-0 items-center gap-2">
                <span className="rounded-full border border-primary/20 bg-primary/10 px-2.5 py-0.5 text-xs font-semibold text-primary">
                  {tr('Lượt', 'Turn')} {activeTurn + 1} / {turns.length}
                </span>
                <button type="button" onClick={() => setPanelOpen((open) => !open)} className="rounded border border-border p-1.5 text-muted-foreground hover:bg-muted" title={panelOpen ? tr('Thu gọn khung lượt thoại', 'Hide dialogue panel') : tr('Mở khung lượt thoại', 'Show dialogue panel')} aria-label={panelOpen ? tr('Thu gọn khung lượt thoại', 'Hide dialogue panel') : tr('Mở khung lượt thoại', 'Show dialogue panel')} aria-controls="podcast-dialogue-panel" aria-expanded={panelOpen}>
                  {panelOpen ? <PanelRightClose className="h-4 w-4" /> : <PanelRightOpen className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <div className="relative flex min-h-[260px] flex-1 flex-col justify-between p-6 sm:p-8">
              <div className="mb-5 flex h-16 items-center justify-center gap-1 overflow-hidden rounded-xl border border-border bg-muted/50 px-4" aria-hidden="true">
                {Array.from({ length: 48 }, (_, index) => (
                  <span
                    key={index}
                    className={`w-1 rounded-full transition-all duration-300 ${index / 47 <= progress / 100 ? 'bg-primary' : 'bg-muted-foreground/25'} ${state === 'playing' && index % 5 === activeTurn % 5 ? 'animate-pulse' : ''}`}
                    style={{ height: `${14 + ((index * 17) % 38)}px` }}
                  />
                ))}
              </div>
              <div className="grid gap-6 sm:grid-cols-2">
                {/* Speaker 0: Giảng viên */}
                <div
                  className={`flex items-center gap-4 rounded-xl border p-4 transition-all duration-300 ${
                    isInstructorActive && state === 'playing'
                      ? 'border-indigo-400/60 bg-indigo-500/20 shadow-lg shadow-indigo-500/20 ring-2 ring-indigo-400/50'
                      : 'border-border bg-background opacity-80'
                  }`}
                >
                  <div className="relative">
                    <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 to-blue-500 text-white shadow-md">
                      <GraduationCap className="h-6 w-6" />
                    </span>
                    {isInstructorActive && state === 'playing' && (
                      <span className="absolute -bottom-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-emerald-500 text-[9px] font-bold text-white shadow">
                        ✓
                      </span>
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-bold text-foreground">{speakers[0]?.name || tr('Giảng viên', 'Instructor')}</p>
                      {isInstructorActive && state === 'playing' && (
                        <div className="flex items-end gap-0.5">
                          <span className="h-3 w-1 animate-bounce rounded-full bg-indigo-400" style={{ animationDelay: '0ms' }} />
                          <span className="h-4 w-1 animate-bounce rounded-full bg-indigo-400" style={{ animationDelay: '150ms' }} />
                          <span className="h-2 w-1 animate-bounce rounded-full bg-indigo-400" style={{ animationDelay: '300ms' }} />
                        </div>
                      )}
                    </div>
                    <p className="truncate text-xs text-muted-foreground">{speakers[0]?.role || tr('Giải thích và dẫn dắt', 'Explains and guides')}</p>
                  </div>
                </div>

                {/* Speaker 1: Người học */}
                <div
                  className={`flex items-center gap-4 rounded-xl border p-4 transition-all duration-300 ${
                    !isInstructorActive && state === 'playing'
                      ? 'border-emerald-400/60 bg-emerald-500/20 shadow-lg shadow-emerald-500/20 ring-2 ring-emerald-400/50'
                      : 'border-border bg-background opacity-80'
                  }`}
                >
                  <div className="relative">
                    <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-500 text-white shadow-md">
                      <User className="h-6 w-6" />
                    </span>
                    {!isInstructorActive && state === 'playing' && (
                      <span className="absolute -bottom-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-emerald-500 text-[9px] font-bold text-white shadow">
                        ✓
                      </span>
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-bold text-foreground">{speakers[1]?.name || tr('Người học', 'Learner')}</p>
                      {!isInstructorActive && state === 'playing' && (
                        <div className="flex items-end gap-0.5">
                          <span className="h-3 w-1 animate-bounce rounded-full bg-emerald-400" style={{ animationDelay: '0ms' }} />
                          <span className="h-4 w-1 animate-bounce rounded-full bg-emerald-400" style={{ animationDelay: '150ms' }} />
                          <span className="h-2 w-1 animate-bounce rounded-full bg-emerald-400" style={{ animationDelay: '300ms' }} />
                        </div>
                      )}
                    </div>
                    <p className="truncate text-xs text-muted-foreground">{speakers[1]?.role || tr('Đặt câu hỏi và phản biện', 'Asks questions and challenges ideas')}</p>
                  </div>
                </div>
              </div>

              {/* Subtitle Banner Display */}
              <div className="mt-6 rounded-2xl border border-border bg-muted/45 p-5">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${isInstructorActive ? 'bg-indigo-500/20 text-indigo-300' : 'bg-emerald-500/20 text-emerald-300'}`}>
                    {currentTurn?.speaker_name || (isInstructorActive ? speakers[0]?.name : speakers[1]?.name)}
                  </span>
                  {currentTurn?.segment && <span className="text-xs text-muted-foreground">{currentTurn.segment}</span>}
                </div>
                <p className="text-base font-medium leading-relaxed text-foreground sm:text-lg">
                  {currentTurn?.text}
                </p>
              </div>
            </div>

            <div className="border-t border-border bg-muted/25 p-4">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => {
                    if (state === 'playing') {
                      window.speechSynthesis.pause();
                      setState('paused');
                    } else if (state === 'paused') {
                      window.speechSynthesis.resume();
                      setState('playing');
                    } else {
                      void playFromTurn(activeTurn);
                    }
                  }}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-lg transition hover:scale-105"
                  aria-label={state === 'playing' ? tr('Tạm dừng podcast', 'Pause podcast') : tr('Phát podcast', 'Play podcast')}
                >
                  {state === 'playing' ? <Pause className="h-5 w-5" /> : <Play className="ml-0.5 h-5 w-5" />}
                </button>
                <div className="min-w-0 flex-1">
                  <input
                    type="range"
                    min={0}
                    max={Math.max(0, turns.length - 1)}
                    value={activeTurn}
                    onChange={(event) => {
                      stop(false);
                      setActiveTurn(Number(event.target.value));
                    }}
                    className="h-2 w-full cursor-pointer accent-primary"
                    aria-label={tr('Chọn lượt thoại', 'Select dialogue turn')}
                  />
                  <div className="mt-1 flex justify-between text-xs text-muted-foreground">
                    <span>{Math.round(progress)}% {tr('hoàn thành', 'complete')}</span>
                    <span>{payload?.estimated_seconds ? `${Math.ceil(payload.estimated_seconds / 60)} ${tr('phút', 'minutes')}` : `${turns.length} ${tr('lượt đối thoại', 'dialogue turns')}`}</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => stop()}
                  className="rounded-lg border border-border p-2 text-muted-foreground hover:bg-muted hover:text-foreground"
                  aria-label={tr('Dừng podcast', 'Stop podcast')}
                >
                  <Square className="h-4 w-4" />
                </button>
                <PlaybackRatePopover
                  value={rate}
                  options={[0.9, 1.08, 1.25, 1.5]}
                  onChange={(value) => {
                    stop(false);
                    setRate(value);
                  }}
                />
              </div>
            </div>
          </div>

          <aside id="podcast-dialogue-panel" aria-hidden={!panelOpen} className={`flex min-w-0 flex-col overflow-hidden rounded-xl bg-card transition-[max-height,opacity,transform] duration-300 ${panelOpen ? 'max-h-[580px] border border-border opacity-100 translate-x-0' : 'max-h-0 border-0 opacity-0 translate-x-full xl:max-h-[580px]'}`}>
            <div className="border-b border-border p-3">
              <h4 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">{tr('Danh sách lượt thoại', 'Dialogue turns')} ({turns.length})</h4>
            </div>
            <div className="flex-1 space-y-2 overflow-y-auto p-3">
              {turns.map((turn, index) => {
                const isInst = (turn.speaker || 0) === 0;
                const active = index === activeTurn;
                return (
                  <button
                    key={`${turn.segment}-${index}`}
                    type="button"
                    tabIndex={panelOpen ? 0 : -1}
                    onClick={() => {
                      stop(false);
                      setActiveTurn(index);
                    }}
                    className={`flex w-full gap-2.5 rounded-xl border p-2.5 text-left transition ${
                      active ? 'border-primary/40 bg-primary/[0.08] shadow-sm' : 'border-border bg-card hover:bg-muted/40'
                    }`}
                  >
                    <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${isInst ? 'bg-primary text-primary-foreground' : 'bg-emerald-500/15 text-emerald-600'}`}>
                      {isInst ? 'GV' : 'NH'}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center justify-between gap-1">
                        <span className="text-xs font-semibold">{turn.speaker_name || speakers[turn.speaker || 0]?.name}</span>
                        {turn.segment && <span className="truncate text-[10px] text-muted-foreground">{turn.segment}</span>}
                      </span>
                      <span className="mt-1 block whitespace-pre-wrap break-words text-xs leading-relaxed text-foreground">{turn.text}</span>
                    </span>
                  </button>
                );
              })}
            </div>
          </aside>
      </div>
    </div>
  );
}

function MindMap({ title, content, payload }: Pick<Props, 'title' | 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const [zoom, setZoom] = useState(1);
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  const rootLabel = sections[0]?.level === 1 ? sections[0].title : title;
  const branchSections = sections[0]?.level === 1 ? sections.slice(1) : sections;
  const textMapNodes = (() => {
    const nodes: NonNullable<ArtifactRenderPayload['nodes']> = [];
    let currentBranchId: string | null = null;
    let childIndex = 0;
    cleanMarkdown(content).split('\n').forEach((rawLine) => {
      const line = rawLine.trim();
      if (!line) return;
      const rootMatch = line.match(/^(?:chủ đề trung tâm|central topic)\s*:\s*(.+)$/i);
      if (rootMatch) {
        nodes.push({ id: 'root', label: rootMatch[1].trim(), parent_id: null, depth: 0 });
        return;
      }
      const branchMatch = line.match(/^(?:nhánh|branch)\s*\d*\s*:\s*(.+)$/i);
      if (branchMatch) {
        currentBranchId = `branch-${nodes.filter((node) => node.depth === 1).length}`;
        childIndex = 0;
        nodes.push({
          id: currentBranchId,
          label: branchMatch[1].trim(),
          parent_id: 'root',
          depth: 1,
        });
        return;
      }
      const childMatch = line.match(/^(?:[-*+]|\d+[.)])\s*(.+)$/);
      if (childMatch && currentBranchId) {
        nodes.push({
          id: `${currentBranchId}-child-${childIndex++}`,
          label: childMatch[1].trim(),
          parent_id: currentBranchId,
          depth: 2,
        });
      }
    });
    if (nodes.length && !nodes.some((node) => node.id === 'root')) {
      nodes.unshift({ id: 'root', label: title, parent_id: null, depth: 0 });
    }
    return nodes;
  })();
  const sourceNodes: NonNullable<ArtifactRenderPayload['nodes']> = payload?.nodes?.length
    ? payload.nodes
    : textMapNodes.length > 1
      ? textMapNodes
    : [
        { id: 'root', label: rootLabel, parent_id: null, depth: 0 },
        ...branchSections.slice(0, 6).flatMap((section, sectionIndex) => {
          const branchId = `branch-${sectionIndex}`;
          return [
            { id: branchId, label: section.title, parent_id: 'root', depth: 1 },
            ...(section.items || []).slice(0, 3).map((item, itemIndex) => ({
              id: `${branchId}-${itemIndex}`,
              label: item,
              parent_id: branchId,
              depth: 2,
            })),
          ];
        }),
      ];
  const nodeIds = new Set(sourceNodes.map((node) => node.id));
  const rootNode =
    sourceNodes.find((node) => {
      const parentId = node.parent_id ?? node.parentId;
      return !parentId || !nodeIds.has(parentId);
    }) || sourceNodes[0];
  const rootId = rootNode?.id || 'root';
  const branches = sourceNodes.filter((node) => (node.parent_id ?? node.parentId) === rootId);
  const effectiveBranches = branches.length
    ? branches
    : sourceNodes.filter((node) => node.id !== rootId && (node.depth ?? 1) === 1);
  const childrenByBranch = new Map(
    effectiveBranches.map((branch) => [
      branch.id,
      sourceNodes.filter((node) => (node.parent_id ?? node.parentId) === branch.id),
    ])
  );
  const branchHeights = effectiveBranches.map((branch) =>
    Math.max(112, (childrenByBranch.get(branch.id)?.length || 1) * 64)
  );
  const canvasHeight = Math.max(540, branchHeights.reduce((total, height) => total + height, 0) + 70);
  const positions = new Map<string, { x: number; y: number }>();
  positions.set(rootId, { x: 145, y: canvasHeight / 2 });
  let laneTop = 35;
  effectiveBranches.forEach((branch, branchIndex) => {
    const laneHeight = branchHeights[branchIndex];
    const branchY = laneTop + laneHeight / 2;
    positions.set(branch.id, { x: 480, y: branchY });
    const children = childrenByBranch.get(branch.id) || [];
    children.forEach((child, childIndex) => {
      positions.set(child.id, {
        x: 840,
        y: laneTop + ((childIndex + 1) * laneHeight) / (children.length + 1),
      });
    });
    laneTop += laneHeight;
  });
  const palette = ['#2563eb', '#059669', '#d97706', '#e11d48', '#0891b2', '#7c3aed'];

  useEffect(() => setZoom(1), [content]);

  return (
    <div className="space-y-4">
      <section className="overflow-hidden rounded-xl border border-border bg-card">
        <header className="flex items-center justify-between gap-3 border-b border-border bg-muted/25 px-3 py-2.5">
          <div className="flex items-center gap-2 text-sm">
            <span className="font-semibold">{tr('Cây kiến thức', 'Knowledge map')}</span>
            <span className="text-xs text-muted-foreground">
              {effectiveBranches.length} {tr('nhánh', 'branches')} · {Math.max(0, sourceNodes.length - effectiveBranches.length - 1)} {tr('ý con', 'child ideas')}
            </span>
          </div>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setZoom((value) => Math.max(0.75, Number((value - 0.15).toFixed(2))))}
              disabled={zoom <= 0.75}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground transition hover:bg-muted disabled:opacity-40"
              aria-label={tr('Thu nhỏ mind map', 'Zoom out mind map')}
            >
              <ZoomOut className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setZoom(1)}
              className="min-w-14 rounded-lg border border-border bg-background px-2 py-1.5 text-xs font-semibold tabular-nums transition hover:bg-muted"
              aria-label={tr('Đặt lại độ thu phóng', 'Reset zoom')}
            >
              {Math.round(zoom * 100)}%
            </button>
            <button
              type="button"
              onClick={() => setZoom((value) => Math.min(1.45, Number((value + 0.15).toFixed(2))))}
              disabled={zoom >= 1.45}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground transition hover:bg-muted disabled:opacity-40"
              aria-label={tr('Phóng to mind map', 'Zoom in mind map')}
            >
              <ZoomIn className="h-4 w-4" />
            </button>
          </div>
        </header>
        <div className="overflow-auto bg-background">
          <div style={{ width: `${zoom * 100}%`, minWidth: `${860 * zoom}px` }}>
            <svg
              viewBox={`0 0 1100 ${canvasHeight}`}
              className="min-h-[520px] w-full"
              style={{ aspectRatio: `1100 / ${canvasHeight}` }}
              role="img"
              aria-label="Mind map"
            >
          <rect width="1100" height={canvasHeight} className="fill-background" />
          {sourceNodes.map((node) => {
            const parentId = node.parent_id ?? node.parentId;
            if (!parentId) return null;
            const from = positions.get(parentId);
            const to = positions.get(node.id);
            if (!from || !to) return null;
            const isBranch = effectiveBranches.some((branch) => branch.id === node.id);
            const branchIndex = Math.max(
              0,
              effectiveBranches.findIndex((branch) => branch.id === (isBranch ? node.id : parentId))
            );
            return (
              <path
                key={`edge-${node.id}`}
                d={`M ${from.x} ${from.y} C ${from.x + 120} ${from.y}, ${to.x - 120} ${to.y}, ${to.x} ${to.y}`}
                fill="none"
                stroke={palette[branchIndex % palette.length]}
                strokeWidth={node.depth === 1 ? 3 : 2}
                strokeOpacity="0.68"
              />
            );
          })}
          {sourceNodes.map((node) => {
            const point = positions.get(node.id);
            if (!point) return null;
            const isRoot = node.id === rootId;
            const parentId = node.parent_id ?? node.parentId;
            const isBranch = effectiveBranches.some((branch) => branch.id === node.id);
            const branchIndex = Math.max(0, effectiveBranches.findIndex((branch) => branch.id === (isBranch ? node.id : parentId)));
            const width = isRoot ? 220 : isBranch ? 210 : 230;
            const height = isRoot ? 80 : isBranch ? 66 : 56;
            return (
              <g key={node.id} transform={`translate(${point.x - width / 2} ${point.y - height / 2})`}>
                <rect
                  width={width}
                  height={height}
                  rx="10"
                  fill={isRoot ? 'hsl(var(--primary))' : 'hsl(var(--card))'}
                  stroke={isRoot ? 'hsl(var(--primary))' : palette[branchIndex % palette.length]}
                  strokeWidth={isRoot ? 0 : 2}
                />
                <foreignObject x="8" y="6" width={width - 16} height={height - 12}>
                  <div
                    className={`flex h-full items-center justify-center overflow-hidden text-center text-xs font-semibold leading-snug ${isRoot ? 'text-primary-foreground' : 'text-foreground'}`}
                  >
                    {node.label}
                  </div>
                </foreignObject>
              </g>
            );
          })}
            </svg>
          </div>
        </div>
      </section>
      <details className="rounded-xl border border-border bg-card">
        <summary className="cursor-pointer px-4 py-3 text-sm font-semibold">{tr('Xem nội dung dạng văn bản', 'View text version')}</summary>
        <div className="border-t border-border p-4 text-sm">{markdown(content)}</div>
      </details>
    </div>
  );
}

function CanvasBoard({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  const columns =
    payload?.columns?.length
      ? payload.columns
      : sections.slice(0, 6).map((section, index) => ({
          id: `column-${index}`,
          title: section.title,
          cards: (section.items?.length ? section.items : [section.body || '']).filter(Boolean).slice(0, 6),
        }));
  const accents = ['border-t-blue-500', 'border-t-emerald-500', 'border-t-amber-500', 'border-t-rose-500', 'border-t-cyan-500', 'border-t-violet-500'];

  return (
    <div className="space-y-4">
      <section className="overflow-hidden rounded-xl border border-border bg-card">
        <header className="flex items-center justify-between gap-3 border-b border-border bg-muted/25 px-4 py-3">
          <div>
            <h3 className="text-sm font-semibold">{tr('Luồng kiến thức', 'Knowledge flow')}</h3>
            <p className="text-xs text-muted-foreground">{tr('Theo dõi nội dung từ nền tảng đến vận dụng.', 'Follow the material from foundations to application.')}</p>
          </div>
          <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
            {columns.length} {tr('bước', 'steps')}
          </span>
        </header>
        <div
        className="scrollbar-thin overflow-x-auto bg-background p-4"
        style={{
          backgroundImage:
            'linear-gradient(hsl(var(--border) / 0.45) 1px, transparent 1px), linear-gradient(90deg, hsl(var(--border) / 0.45) 1px, transparent 1px)',
          backgroundSize: '24px 24px',
        }}
      >
        <div className="flex min-w-max items-stretch py-1">
          {columns.map((column, columnIndex) => (
            <div key={column.id} className="flex items-center">
              <section
                className={`h-full w-[270px] border-t-4 ${accents[columnIndex % accents.length]} rounded-lg border-x border-b border-border bg-card/95 p-3 shadow-sm backdrop-blur-sm`}
              >
                <div className="mb-3 flex items-start gap-2">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-primary/10 text-xs font-bold text-primary">
                    {columnIndex + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <h3 className="line-clamp-2 min-h-10 text-sm font-semibold leading-5">{column.title}</h3>
                    <p className="mt-0.5 text-xs text-muted-foreground">{column.cards.length} {tr('thẻ kiến thức', 'knowledge cards')}</p>
                  </div>
                </div>
                <div className="space-y-2">
                  {column.cards.map((card, cardIndex) => (
                    <article
                      key={`${card}-${cardIndex}`}
                      className="group relative rounded-lg border border-border bg-background p-3 pl-9 text-sm leading-relaxed text-foreground shadow-sm transition hover:border-primary/35 hover:shadow-md"
                    >
                      <span className="absolute left-3 top-3 flex h-4 w-4 items-center justify-center rounded-full bg-primary/10 text-[10px] font-bold text-primary">
                        {cardIndex + 1}
                      </span>
                      <span className="text-muted-foreground group-hover:text-foreground">{card}</span>
                    </article>
                  ))}
                </div>
              </section>
              {columnIndex < columns.length - 1 && (
                <span className="mx-2 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-primary/20 bg-primary/10 text-primary shadow-sm">
                  <ArrowRight className="h-4 w-4" />
                </span>
              )}
            </div>
          ))}
        </div>
      </div>
      </section>
      <details className="rounded-xl border border-border bg-card">
        <summary className="cursor-pointer px-4 py-3 text-sm font-semibold">{tr('Xem nội dung chi tiết', 'View detailed content')}</summary>
        <div className="border-t border-border p-4 text-sm">{markdown(content)}</div>
      </details>
    </div>
  );
}

function ComparisonMatrix({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const comparison = payload?.comparison;
  const headers = comparison?.headers || [];
  const rows = comparison?.rows || [];
  const synthesis = comparison?.synthesis || [];

  if (headers.length < 2 || rows.length === 0) {
    return markdown(content, 'rounded-xl border border-border bg-card p-5');
  }

  return (
    <div className="space-y-4">
      <section className="overflow-hidden rounded-xl border border-border bg-card">
        <header className="flex items-center justify-between gap-3 border-b border-border bg-muted/25 px-4 py-3">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <GitCompare className="h-4 w-4" />
            </span>
            <div>
              <h3 className="text-sm font-semibold">{tr('Ma trận đối chiếu nguồn', 'Source comparison matrix')}</h3>
              <p className="text-xs text-muted-foreground">{tr('Cùng tiêu chí, tách rõ dữ kiện của từng nguồn.', 'Compare each source independently against the same criteria.')}</p>
            </div>
          </div>
          <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
            {headers.length - 1} {tr('nguồn', 'sources')} · {rows.length} {tr('tiêu chí', 'criteria')}
          </span>
        </header>
        <div className="max-w-full overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-sm">
            <thead className="bg-muted/70">
              <tr>
                {headers.map((header, index) => (
                  <th
                    key={`${header}-${index}`}
                    className={`border-b border-r border-border px-4 py-3 text-left align-top font-semibold last:border-r-0 ${index === 0 ? 'sticky left-0 z-10 w-44 bg-muted' : 'min-w-56'}`}
                  >
                    {header || (index === 0 ? tr('Tiêu chí', 'Criterion') : `${tr('Nguồn', 'Source')} ${index}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIndex) => (
                <tr key={`${row.criterion}-${rowIndex}`} className="border-b border-border last:border-b-0 even:bg-muted/20 hover:bg-primary/[0.04]">
                  <th className="sticky left-0 z-[1] border-r border-border bg-card px-4 py-3 text-left align-top font-semibold text-foreground">
                    {row.criterion || `${tr('Tiêu chí', 'Criterion')} ${rowIndex + 1}`}
                  </th>
                  {headers.slice(1).map((_, valueIndex) => (
                    <td key={valueIndex} className="border-r border-border px-4 py-3 align-top leading-relaxed text-muted-foreground last:border-r-0">
                      {compactMarkdown(row.values[valueIndex] || tr('Nguồn không nêu rõ.', 'The source does not specify this.'))}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {synthesis.length > 0 && (
        <div className="grid gap-3 lg:grid-cols-3">
          {synthesis.map((section, index) => {
            const accent = index === 0
              ? 'border-emerald-500/25 bg-emerald-500/[0.05]'
              : index === 1
                ? 'border-amber-500/25 bg-amber-500/[0.05]'
                : 'border-primary/25 bg-primary/[0.05]';
            return (
              <section key={`${section.title}-${index}`} className={`rounded-xl border p-4 ${accent}`}>
                <h3 className="text-sm font-semibold">{section.title}</h3>
                {section.body && <div className="mt-2 text-sm text-muted-foreground">{compactMarkdown(section.body)}</div>}
                {(section.items || []).length > 0 && (
                  <ul className="mt-2 space-y-2 text-sm leading-relaxed text-muted-foreground">
                    {(section.items || []).map((item, itemIndex) => (
                      <li key={itemIndex} className="flex items-start gap-2">
                        <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-current opacity-60" />
                        <span>{compactMarkdown(item)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}

function AnnotatedReading({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const fallbackSections = artifactSections(content, payload, tr('Nội dung', 'Content'));
  const annotations = payload?.annotations?.length
    ? payload.annotations
    : fallbackSections.map((section, index) => ({
        id: `annotation-${index}`,
        title: section.title,
        excerpt: section.body || '',
        label: tr('Ý quan trọng', 'Key point'),
        annotation: (section.items || []).join('\n'),
        significance: '',
        question: '',
        connection: '',
      }));
  const [activeIndex, setActiveIndex] = useState(0);
  const active = annotations[Math.min(activeIndex, Math.max(0, annotations.length - 1))];

  useEffect(() => setActiveIndex(0), [content]);

  if (!active) return markdown(content, 'rounded-xl border border-border bg-card p-5');

  return (
    <section className="overflow-hidden rounded-xl border border-border bg-card">
      <header className="flex items-center justify-between gap-3 border-b border-border bg-muted/25 px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-300">
            <Highlighter className="h-4 w-4" />
          </span>
          <div>
            <h3 className="text-sm font-semibold">{tr('Bản đọc có chú thích', 'Annotated reading')}</h3>
            <p className="text-xs text-muted-foreground">{tr('Đọc trích đoạn và kiểm tra ghi chú bên lề.', 'Read each excerpt and review its margin notes.')}</p>
          </div>
        </div>
        <span className="text-xs font-semibold tabular-nums text-muted-foreground">
          {activeIndex + 1}/{annotations.length}
        </span>
      </header>

      <div className="grid min-h-[470px] lg:grid-cols-[250px_minmax(0,1fr)]">
        <nav className="scrollbar-thin max-h-[620px] space-y-1 overflow-y-auto border-b border-border bg-muted/15 p-2 lg:border-b-0 lg:border-r">
          {annotations.map((annotation, index) => (
            <button
              key={annotation.id || index}
              type="button"
              onClick={() => setActiveIndex(index)}
              className={`w-full rounded-lg border px-3 py-2.5 text-left transition ${
                activeIndex === index
                  ? 'border-primary/40 bg-primary/10 text-foreground'
                  : 'border-transparent text-muted-foreground hover:border-border hover:bg-background'
              }`}
            >
              <span className="text-[11px] font-semibold uppercase tracking-wide text-primary">{tr('Đoạn', 'Passage')} {index + 1}</span>
              <span className="mt-0.5 line-clamp-2 block text-sm font-medium leading-snug">{annotation.title}</span>
            </button>
          ))}
        </nav>

        <article className="min-w-0 p-5 lg:p-6">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <span className="inline-flex rounded-full border border-amber-500/25 bg-amber-500/10 px-2.5 py-1 text-xs font-semibold text-amber-700 dark:text-amber-300">
                {active.label || tr('Ý quan trọng', 'Key point')}
              </span>
              <h2 className="mt-3 text-base font-semibold leading-snug">{active.title}</h2>
            </div>
          </div>

          {active.excerpt && (
            <blockquote className="relative mt-4 rounded-xl border border-primary/15 bg-primary/[0.04] px-5 py-4 text-sm leading-7 text-foreground before:absolute before:bottom-3 before:left-0 before:top-3 before:w-1 before:rounded-r before:bg-primary">
              “{plainText(active.excerpt)}”
            </blockquote>
          )}

          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <section className="rounded-xl border border-border bg-background p-4 md:col-span-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-primary">{tr('Chú thích', 'Annotation')}</p>
              <div className="mt-2 text-sm leading-relaxed text-muted-foreground">
                {active.annotation ? compactMarkdown(active.annotation) : tr('Chưa có chú thích.', 'No annotation available.')}
              </div>
            </section>
            <section className="rounded-xl border border-emerald-500/20 bg-emerald-500/[0.05] p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-300">{tr('Vì sao quan trọng', 'Why it matters')}</p>
              <div className="mt-2 text-sm leading-relaxed text-muted-foreground">
                {active.significance ? compactMarkdown(active.significance) : tr('Nguồn chưa nêu rõ vai trò của đoạn này.', 'The source does not explain why this passage matters.')}
              </div>
            </section>
            <section className="rounded-xl border border-violet-500/20 bg-violet-500/[0.05] p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-violet-700 dark:text-violet-300">{tr('Liên hệ', 'Connection')}</p>
              <div className="mt-2 text-sm leading-relaxed text-muted-foreground">
                {active.connection ? compactMarkdown(active.connection) : tr('Chưa có liên hệ bổ sung.', 'No additional connection is available.')}
              </div>
            </section>
          </div>

          {active.question && (
            <div className="mt-3 flex items-start gap-3 rounded-xl border border-amber-500/25 bg-amber-500/[0.06] p-4">
              <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-amber-700 dark:text-amber-300">{tr('Câu hỏi bên lề', 'Margin question')}</p>
                <div className="mt-1 text-sm font-medium leading-relaxed">{compactMarkdown(active.question)}</div>
              </div>
            </div>
          )}

          <div className="mt-5 flex items-center justify-between">
            <button
              type="button"
              onClick={() => setActiveIndex((value) => Math.max(0, value - 1))}
              disabled={activeIndex === 0}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-sm font-semibold transition hover:bg-muted disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
              {tr('Đoạn trước', 'Previous passage')}
            </button>
            <button
              type="button"
              onClick={() => setActiveIndex((value) => Math.min(annotations.length - 1, value + 1))}
              disabled={activeIndex >= annotations.length - 1}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:opacity-40"
            >
              {tr('Đoạn tiếp', 'Next passage')}
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </article>
      </div>
    </section>
  );
}

function StudyPlan({ content, payload, initialProgress, onProgress }: Pick<Props, 'content' | 'payload' | 'initialProgress' | 'onProgress'>) {
  const tr = useArtifactTranslation();
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  const fallbackSteps = payload?.steps?.length
    ? payload.steps
    : sections.map((section) => ({ title: section.title, description: section.body, tasks: section.items || [] }));
  const rawDays = payload?.study_schedule?.days?.length
    ? payload.study_schedule.days
    : fallbackSteps.map((step) => ({
        title: step.title,
        objective: step.description,
        duration_minutes: 0,
        tasks: (step.tasks || []).map((task) => ({ label: tr('Hoạt động', 'Activity'), text: task })),
      }));
  const days = rawDays.map((day) => ({
    ...day,
    tasks: normalizePlanTasks(day.tasks || [], tr('Hoạt động', 'Activity'), tr('Tự kiểm tra', 'Self-check')),
  }));
  const [completed, setCompleted] = useState<Record<string, boolean>>(initialProgress?.completed_tasks || {});
  const [saving, setSaving] = useState(false);
  const [viewMode] = useState<'video' | 'checklist'>('checklist');
  const [activeDayIndex, setActiveDayIndex] = useState(0);
  const [playbackState, setPlaybackState] = useState<'idle' | 'playing' | 'paused'>('idle');
  const [rate, setRate] = useState(1);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const playbackTokenRef = useRef(0);

  const allTasks = days.flatMap((day, dayIndex) =>
    (day.tasks || []).flatMap((task, taskIndex) =>
      task.text && task.kind !== 'reference' ? [`${dayIndex}-${taskIndex}`] : [],
    ),
  );
  const completedCount = allTasks.filter((key) => completed[key]).length;
  const progress = allTasks.length ? Math.round((completedCount / allTasks.length) * 100) : 0;
  const totalMinutes = payload?.study_schedule?.total_minutes || days.reduce((total, day) => total + (day.duration_minutes || 0), 0);

  useEffect(() => () => {
    playbackTokenRef.current += 1;
    window.speechSynthesis?.cancel();
  }, []);

  const stopPlayback = () => {
    playbackTokenRef.current += 1;
    window.speechSynthesis?.cancel();
    setPlaybackState('idle');
  };

  const playPlanFromDay = async (dayIndex: number) => {
    if (!days.length || !('speechSynthesis' in window)) return;
    const token = ++playbackTokenRef.current;
    window.speechSynthesis.cancel();
    const voices = await loadSpeechVoices();
    if (token !== playbackTokenRef.current) return;
    const planScript = days.map((day) => [day.title, day.objective, ...(day.tasks || []).map((task) => task.text)].filter(Boolean).join(' ')).join(' ');
    const presenterVoice = selectSpeechPersona(voices, detectSpeechLanguage(planScript));

    const playDay = (index: number) => {
      const day = days[index];
      if (!day || token !== playbackTokenRef.current) {
        setPlaybackState('idle');
        return;
      }
      setActiveDayIndex(index);
      const tasksText = (day.tasks || []).map((t) => `${t.label || tr('Hoạt động', 'Activity')}: ${t.text}`).join('. ');
      const scriptText = tr(
        `Ngày ${index + 1}: ${day.title}. ${day.objective ? `Mục tiêu: ${day.objective}. ` : ''}${tasksText}`,
        `Day ${index + 1}: ${day.title}. ${day.objective ? `Objective: ${day.objective}. ` : ''}${tasksText}`,
      );
      const segments = buildSpeechSegments(scriptText);

      const playSegment = (segmentIndex: number) => {
        if (token !== playbackTokenRef.current) return;
        const segment = segments[segmentIndex];
        if (!segment) {
          window.setTimeout(() => playDay(index + 1), 350);
          return;
        }
        const utterance = new SpeechSynthesisUtterance(segment.text);
        utterance.lang = segment.language;
        utterance.rate = rate;
        utterance.pitch = 1.0;
        if (presenterVoice) utterance.voice = presenterVoice;
        utterance.onend = () => {
          if (token !== playbackTokenRef.current) return;
          window.setTimeout(() => playSegment(segmentIndex + 1), 20);
        };
        utterance.onerror = (event) => {
          if (token !== playbackTokenRef.current) return;
          if (event.error !== 'canceled' && event.error !== 'interrupted') {
            window.setTimeout(() => playSegment(segmentIndex + 1), 50);
          }
        };
        window.speechSynthesis.speak(utterance);
      };

      playSegment(0);
    };

    setPlaybackState('playing');
    playDay(dayIndex);
  };

  const save = async () => {
    setSaving(true);
    try {
      await onProgress?.({ kind: 'study_plan', completed_tasks: completed, updated_at: new Date().toISOString() });
    } catch {
      return;
    } finally {
      setSaving(false);
    }
  };

  const currentDay = days[Math.min(activeDayIndex, Math.max(0, days.length - 1))];

  return (
    <div className={`space-y-4 ${isFullscreen ? 'fixed inset-0 z-50 overflow-y-auto bg-slate-950 p-4 sm:p-6 text-white' : ''}`}>
      {viewMode === 'video' ? (
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
          {/* Main Video Presentation Stage */}
          <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 text-white shadow-2xl">
            {/* Stage Header */}
            <div className="flex items-center justify-between border-b border-white/10 px-5 py-3">
              <div className="flex items-center gap-2">
                <span className="flex h-2.5 w-2.5 rounded-full bg-indigo-500">
                  {playbackState === 'playing' && <span className="h-2.5 w-2.5 animate-ping rounded-full bg-indigo-400" />}
                </span>
                <span className="text-xs font-bold uppercase tracking-wider text-slate-300">{tr('Trình bày kế hoạch học tập', 'Study plan presentation')}</span>
              </div>
              <span className="rounded-full border border-white/15 bg-white/10 px-3 py-0.5 text-xs font-bold text-sky-300">
                {tr('NGÀY', 'DAY')} {activeDayIndex + 1} / {days.length}
              </span>
            </div>

            {/* Slide Body */}
            <div className="relative flex min-h-[300px] flex-1 flex-col justify-between p-6 sm:p-8">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1 rounded-full bg-indigo-500/20 px-3 py-1 text-xs font-semibold text-indigo-300 border border-indigo-500/30">
                    <CalendarDays className="h-3.5 w-3.5" />
                    {tr('Chặng học tập ngày', 'Study stage for day')} {activeDayIndex + 1}
                  </span>
                  {Boolean(currentDay?.duration_minutes) && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-slate-300">
                      <Clock3 className="h-3.5 w-3.5" />
                      {currentDay.duration_minutes} {tr('phút học', 'study minutes')}
                    </span>
                  )}
                </div>

                <h2 className="mt-4 text-2xl font-bold leading-tight text-white sm:text-3xl">
                  {currentDay?.title}
                </h2>

                {currentDay?.objective && (
                  <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.05] p-4">
                    <p className="text-xs font-bold uppercase tracking-wider text-sky-300">{tr('Mục tiêu ngày', 'Daily objective')}</p>
                    <p className="mt-1 text-sm leading-relaxed text-slate-200">{currentDay.objective}</p>
                  </div>
                )}

                {currentDay?.tasks && currentDay.tasks.length > 0 && (
                  <div className="mt-4 grid gap-2 sm:grid-cols-2">
                    {currentDay.tasks.filter((t) => t.text).map((task, idx) => (
                      <div key={idx} className="rounded-lg border border-white/10 bg-white/[0.04] p-3">
                        <span className="text-xs font-semibold text-indigo-300">{task.label || tr('Hoạt động', 'Activity')}:</span>
                        <p className="mt-1 text-xs leading-relaxed text-slate-300">{task.text}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Real-time Narration Banner */}
              <div className="mt-6 rounded-xl border border-white/15 bg-black/60 p-4 backdrop-blur-md">
                <div className="flex items-center gap-2">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-indigo-600 text-white">
                    <GraduationCap className="h-4 w-4" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-indigo-300">{tr('Hướng dẫn bài giảng', 'Lesson narration')}</span>
                      {playbackState === 'playing' && (
                        <div className="flex items-end gap-0.5">
                          <span className="h-3 w-1 animate-bounce rounded-full bg-indigo-400" style={{ animationDelay: '0ms' }} />
                          <span className="h-4 w-1 animate-bounce rounded-full bg-indigo-400" style={{ animationDelay: '150ms' }} />
                          <span className="h-2 w-1 animate-bounce rounded-full bg-indigo-400" style={{ animationDelay: '300ms' }} />
                        </div>
                      )}
                    </div>
                    <p className="truncate text-xs text-slate-300">{tr('Đang đọc lộ trình học theo từng ngày', 'Reading the day-by-day study plan')}</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Video Controls Bar */}
            <div className="border-t border-white/10 bg-slate-950/80 p-4">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => {
                    if (playbackState === 'playing') {
                      window.speechSynthesis.pause();
                      setPlaybackState('paused');
                    } else if (playbackState === 'paused') {
                      window.speechSynthesis.resume();
                      setPlaybackState('playing');
                    } else {
                      void playPlanFromDay(activeDayIndex);
                    }
                  }}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-lg transition hover:scale-105"
                  aria-label={playbackState === 'playing' ? tr('Tạm dừng kế hoạch', 'Pause plan') : tr('Phát kế hoạch', 'Play plan')}
                >
                  {playbackState === 'playing' ? <Pause className="h-5 w-5" /> : <Play className="ml-0.5 h-5 w-5" />}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    stopPlayback();
                    setActiveDayIndex((prev) => Math.max(0, prev - 1));
                  }}
                  disabled={activeDayIndex === 0}
                  className="rounded-lg border border-white/15 p-2 hover:bg-white/10 disabled:opacity-40"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <div className="min-w-0 flex-1">
                  <div className="h-2 overflow-hidden rounded-full bg-white/15">
                    <div
                      className="h-full bg-primary transition-[width]"
                      style={{ width: `${((activeDayIndex + 1) / days.length) * 100}%` }}
                    />
                  </div>
                  <div className="mt-1 flex justify-between text-xs text-slate-400">
                    <span>{tr('Ngày', 'Day')} {activeDayIndex + 1} / {days.length}</span>
                    <span>{totalMinutes} {tr('phút tổng thời lượng', 'total minutes')}</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    stopPlayback();
                    setActiveDayIndex((prev) => Math.min(days.length - 1, prev + 1));
                  }}
                  disabled={activeDayIndex === days.length - 1}
                  className="rounded-lg border border-white/15 p-2 hover:bg-white/10 disabled:opacity-40"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={stopPlayback}
                  className="rounded-lg border border-white/15 p-2 text-slate-300 hover:bg-white/10"
                >
                  <Square className="h-4 w-4" />
                </button>
                <PlaybackRatePopover
                  value={rate}
                  options={[0.8, 1, 1.25, 1.5]}
                  dark
                  onChange={(value) => {
                    stopPlayback();
                    setRate(value);
                  }}
                />
              </div>
            </div>
          </div>

          {/* Days Sidebar */}
          <aside className="max-h-[580px] space-y-2 overflow-y-auto pr-1">
            {days.map((day, idx) => (
              <button
                key={`${day.title}-${idx}`}
                type="button"
                onClick={() => {
                  stopPlayback();
                  setActiveDayIndex(idx);
                }}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  idx === activeDayIndex
                    ? 'border-primary/40 bg-primary/[0.08] shadow-sm'
                    : 'border-border bg-card hover:bg-muted/50'
                }`}
              >
                <span className="text-[11px] font-bold text-primary">{tr('NGÀY', 'DAY')} {idx + 1}</span>
                <p className="mt-1 line-clamp-2 text-sm font-semibold">{day.title}</p>
                {day.duration_minutes && (
                  <p className="mt-1 text-xs text-muted-foreground">{day.duration_minutes} {tr('phút học', 'study minutes')}</p>
                )}
              </button>
            ))}
          </aside>
        </div>
      ) : (
        /* Standard Checklist View */
        <div className="space-y-4">
          <section className="rounded-xl border border-primary/20 bg-primary/[0.04] p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold">{tr('Tiến độ kế hoạch', 'Plan progress')}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">{days.length} {tr('ngày', 'days')} · {totalMinutes || tr('Chưa xác định', 'Not specified')}{totalMinutes ? ` ${tr('phút', 'minutes')}` : ''}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold text-primary">{progress}%</span>
                <button type="button" onClick={() => void save()} disabled={saving} className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-1.5 text-xs font-semibold hover:bg-muted disabled:opacity-50">
                  <Save className="h-3.5 w-3.5" />
                  {saving ? tr('Đang lưu', 'Saving') : tr('Lưu tiến độ', 'Save progress')}
                </button>
              </div>
            </div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
              <div className="h-full rounded-full bg-primary transition-[width]" style={{ width: `${progress}%` }} />
            </div>
          </section>
          <div className="space-y-0">
            {days.slice(0, 14).map((day, index) => {
              const taskGroups = groupPlanTasks(day.tasks, tr('Hoạt động', 'Activity'));
              return (
              <div key={`${day.title}-${index}`} className="relative grid grid-cols-[42px_1fr] gap-3 pb-5">
                <div className="relative flex justify-center">
                  <span className="z-10 flex h-9 w-9 items-center justify-center rounded-full border border-primary/30 bg-primary text-sm font-bold text-primary-foreground">
                    {index + 1}
                  </span>
                  {index < days.length - 1 && <span className="absolute bottom-[-20px] top-9 w-px bg-border" />}
                </div>
                <section className="rounded-xl border border-border bg-card p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold">{day.title}</h3>
                      {day.objective && <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{day.objective}</p>}
                    </div>
                    {Boolean(day.duration_minutes) && <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2.5 py-1 text-xs font-medium text-muted-foreground"><Clock3 className="h-3.5 w-3.5" />{day.duration_minutes} {tr('phút', 'minutes')}</span>}
                  </div>
                  {taskGroups.length > 0 && (
                    <div className="mt-4 space-y-3">
                      {taskGroups.map((group) => (
                        <section key={group.label}>
                          <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                            {group.label}
                          </h4>
                          <div className="grid gap-2 sm:grid-cols-2">
                            {group.items.map(({ task, taskIndex }) => {
                              const key = `${index}-${taskIndex}`;
                              const checked = Boolean(completed[key]);
                              return (
                                <button key={key} type="button" onClick={() => setCompleted((current) => ({ ...current, [key]: !checked }))} className={`flex gap-2 rounded-lg border px-3 py-2 text-left text-sm transition ${checked ? 'border-emerald-500/30 bg-emerald-500/10 text-muted-foreground' : 'border-border bg-muted/30 hover:bg-muted/60'}`}>
                                  <span className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border ${checked ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-muted-foreground/40'}`}>{checked && <Check className="h-3 w-3" />}</span>
                                  <span className={checked ? 'line-through decoration-emerald-500/50' : ''}>{task.text}</span>
                                </button>
                              );
                            })}
                          </div>
                          {group.references.map(({ task, taskIndex }) => (
                            <details key={`reference-${index}-${taskIndex}`} className="mt-2 rounded-lg border border-sky-500/20 bg-sky-500/[0.06] px-3 py-2 text-sm">
                              <summary className="flex cursor-pointer list-none items-center gap-2 font-semibold text-sky-700 dark:text-sky-300">
                                <BookOpenCheck className="h-4 w-4" />
                                {tr('Đáp án đối chiếu từ nguồn', 'Source-based reference answer')}
                              </summary>
                              <ul className="mt-2 space-y-1.5 border-t border-sky-500/15 pt-2 text-foreground">
                                {task.text.split('\n').filter(Boolean).map((line, lineIndex) => (
                                  <li key={lineIndex} className="flex gap-2 leading-relaxed">
                                    <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-sky-500" />
                                    <span>{line}</span>
                                  </li>
                                ))}
                              </ul>
                            </details>
                          ))}
                        </section>
                      ))}
                    </div>
                  )}
                </section>
              </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

function ExamOutlineView({ content, payload, initialProgress, onProgress }: Pick<Props, 'content' | 'payload' | 'initialProgress' | 'onProgress'>) {
  const tr = useArtifactTranslation();
  const topics = payload?.exam_outline?.topics || [];
  const [mastered, setMastered] = useState<Record<string, boolean>>(initialProgress?.mastered_topics || {});
  const [priority, setPriority] = useState<'all' | 'high' | 'medium' | 'low'>('all');
  const [saving, setSaving] = useState(false);
  const [viewMode] = useState<'video' | 'matrix'>('matrix');
  const [activeTopicIndex, setActiveTopicIndex] = useState(0);
  const [playbackState, setPlaybackState] = useState<'idle' | 'playing' | 'paused'>('idle');
  const [rate, setRate] = useState(1);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const playbackTokenRef = useRef(0);

  const priorityKey = (value?: string) => /cao|high/i.test(value || '') ? 'high' : /thấp|low/i.test(value || '') ? 'low' : 'medium';
  const visibleTopics = topics.filter((topic) => priority === 'all' || priorityKey(topic.priority) === priority);
  const masteredCount = topics.filter((_, index) => mastered[`topic-${index}`]).length;

  useEffect(() => () => {
    playbackTokenRef.current += 1;
    window.speechSynthesis?.cancel();
  }, []);

  if (!topics.length) return <SectionCards content={content} payload={payload} variant="default" />;

  const stopPlayback = () => {
    playbackTokenRef.current += 1;
    window.speechSynthesis?.cancel();
    setPlaybackState('idle');
  };

  const playExamFromTopic = async (topicIndex: number) => {
    if (!topics.length || !('speechSynthesis' in window)) return;
    const token = ++playbackTokenRef.current;
    window.speechSynthesis.cancel();
    const voices = await loadSpeechVoices();
    if (token !== playbackTokenRef.current) return;
    const outlineScript = topics.map((topic) => [topic.title, topic.knowledge, topic.common_errors, topic.review_method].filter(Boolean).join(' ')).join(' ');
    const presenterVoice = selectSpeechPersona(voices, detectSpeechLanguage(outlineScript));

    const playTopic = (index: number) => {
      const topic = topics[index];
      if (!topic || token !== playbackTokenRef.current) {
        setPlaybackState('idle');
        return;
      }
      setActiveTopicIndex(index);
      const scriptText = tr(
        `Chủ đề ${index + 1}: ${topic.title}. Trọng số ${topic.weight_percent || 0} phần trăm, ưu tiên ${topic.priority || 'Trung bình'}. ${topic.knowledge ? `Kiến thức cần làm chủ: ${topic.knowledge}. ` : ''}${topic.common_errors ? `Lỗi cần tránh: ${topic.common_errors}. ` : ''}${topic.review_method ? `Cách ôn tập: ${topic.review_method}.` : ''}`,
        `Topic ${index + 1}: ${topic.title}. Weight ${topic.weight_percent || 0} percent, priority ${topic.priority || 'Medium'}. ${topic.knowledge ? `Knowledge to master: ${topic.knowledge}. ` : ''}${topic.common_errors ? `Errors to avoid: ${topic.common_errors}. ` : ''}${topic.review_method ? `Review method: ${topic.review_method}.` : ''}`,
      );
      const segments = buildSpeechSegments(scriptText);

      const playSegment = (segmentIndex: number) => {
        if (token !== playbackTokenRef.current) return;
        const segment = segments[segmentIndex];
        if (!segment) {
          window.setTimeout(() => playTopic(index + 1), 350);
          return;
        }
        const utterance = new SpeechSynthesisUtterance(segment.text);
        utterance.lang = segment.language;
        utterance.rate = rate;
        utterance.pitch = 1.0;
        if (presenterVoice) utterance.voice = presenterVoice;
        utterance.onend = () => {
          if (token !== playbackTokenRef.current) return;
          window.setTimeout(() => playSegment(segmentIndex + 1), 20);
        };
        utterance.onerror = (event) => {
          if (token !== playbackTokenRef.current) return;
          if (event.error !== 'canceled' && event.error !== 'interrupted') {
            window.setTimeout(() => playSegment(segmentIndex + 1), 50);
          }
        };
        window.speechSynthesis.speak(utterance);
      };

      playSegment(0);
    };

    setPlaybackState('playing');
    playTopic(topicIndex);
  };

  const save = async () => {
    setSaving(true);
    try {
      await onProgress?.({ kind: 'exam_outline', mastered_topics: mastered, updated_at: new Date().toISOString() });
    } catch {
      return;
    } finally {
      setSaving(false);
    }
  };

  const currentTopic = topics[Math.min(activeTopicIndex, Math.max(0, topics.length - 1))];
  const topicTone = priorityKey(currentTopic?.priority);

  return (
    <div className={`space-y-4 ${isFullscreen ? 'fixed inset-0 z-50 overflow-y-auto bg-slate-950 p-4 sm:p-6 text-white' : ''}`}>
      {viewMode === 'video' ? (
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
          {/* Main Video Presentation Canvas */}
          <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 text-white shadow-2xl">
            {/* Header */}
            <div className="flex items-center justify-between border-b border-white/10 px-5 py-3">
              <div className="flex items-center gap-2">
                <span className="flex h-2.5 w-2.5 rounded-full bg-rose-500">
                  {playbackState === 'playing' && <span className="h-2.5 w-2.5 animate-ping rounded-full bg-rose-400" />}
                </span>
                <span className="text-xs font-bold uppercase tracking-wider text-slate-300">{tr('Ôn tập đề cương thi', 'Exam outline review')}</span>
              </div>
              <span className="rounded-full border border-white/15 bg-white/10 px-3 py-0.5 text-xs font-bold text-sky-300">
                {tr('CHỦ ĐỀ', 'TOPIC')} {activeTopicIndex + 1} / {topics.length}
              </span>
            </div>

            {/* Slide Body */}
            <div className="relative flex min-h-[300px] flex-1 flex-col justify-between p-6 sm:p-8">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`rounded-full px-3 py-0.5 text-xs font-bold ${topicTone === 'high' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : topicTone === 'low' ? 'bg-sky-500/20 text-sky-300 border border-sky-500/30' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'}`}>
                    {tr('Mức ưu tiên', 'Priority')}: {currentTopic?.priority || tr('Trung bình', 'Medium')}
                  </span>
                  <span className="rounded-full border border-white/15 bg-white/10 px-3 py-0.5 text-xs font-bold text-primary">
                    {tr('Trọng số', 'Weight')} {currentTopic?.weight_percent || 0}%
                  </span>
                </div>

                <h2 className="mt-4 text-2xl font-bold leading-tight text-white sm:text-3xl">
                  {currentTopic?.title}
                </h2>

                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  {currentTopic?.knowledge && (
                    <div className="rounded-xl border border-white/10 bg-white/[0.05] p-4">
                      <p className="text-xs font-bold uppercase tracking-wider text-sky-300">{tr('Cần làm chủ', 'Knowledge to master')}</p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-200">{currentTopic.knowledge}</p>
                    </div>
                  )}
                  {currentTopic?.common_errors && (
                    <div className="rounded-xl border border-rose-500/20 bg-rose-500/10 p-4">
                      <p className="text-xs font-bold uppercase tracking-wider text-rose-300">{tr('Lỗi thường gặp', 'Common errors')}</p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-200">{currentTopic.common_errors}</p>
                    </div>
                  )}
                  {currentTopic?.question_types && (
                    <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3 sm:col-span-2">
                      <p className="text-xs font-bold uppercase tracking-wider text-indigo-300">{tr('Dạng câu hỏi', 'Question types')}</p>
                      <p className="mt-1 text-xs leading-relaxed text-slate-300">{currentTopic.question_types}</p>
                    </div>
                  )}
                </div>
              </div>

              {/* Subtitle Banner */}
              <div className="mt-6 rounded-xl border border-white/15 bg-black/60 p-4 backdrop-blur-md">
                <div className="flex items-center gap-2">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-rose-600 text-white">
                    <GraduationCap className="h-4 w-4" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-rose-300">{tr('Giảng viên ôn tập', 'Review instructor')}</span>
                      {playbackState === 'playing' && (
                        <div className="flex items-end gap-0.5">
                          <span className="h-3 w-1 animate-bounce rounded-full bg-rose-400" style={{ animationDelay: '0ms' }} />
                          <span className="h-4 w-1 animate-bounce rounded-full bg-rose-400" style={{ animationDelay: '150ms' }} />
                          <span className="h-2 w-1 animate-bounce rounded-full bg-rose-400" style={{ animationDelay: '300ms' }} />
                        </div>
                      )}
                    </div>
                    <p className="truncate text-xs text-slate-300">{tr('Thuyết minh trọng tâm đề cương thi', 'Narrating the key exam topics')}</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Video Controls Bar */}
            <div className="border-t border-white/10 bg-slate-950/80 p-4">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => {
                    if (playbackState === 'playing') {
                      window.speechSynthesis.pause();
                      setPlaybackState('paused');
                    } else if (playbackState === 'paused') {
                      window.speechSynthesis.resume();
                      setPlaybackState('playing');
                    } else {
                      void playExamFromTopic(activeTopicIndex);
                    }
                  }}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-lg transition hover:scale-105"
                  aria-label={playbackState === 'playing' ? tr('Tạm dừng đề cương', 'Pause outline') : tr('Phát đề cương', 'Play outline')}
                >
                  {playbackState === 'playing' ? <Pause className="h-5 w-5" /> : <Play className="ml-0.5 h-5 w-5" />}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    stopPlayback();
                    setActiveTopicIndex((prev) => Math.max(0, prev - 1));
                  }}
                  disabled={activeTopicIndex === 0}
                  className="rounded-lg border border-white/15 p-2 hover:bg-white/10 disabled:opacity-40"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <div className="min-w-0 flex-1">
                  <div className="h-2 overflow-hidden rounded-full bg-white/15">
                    <div
                      className="h-full bg-primary transition-[width]"
                      style={{ width: `${((activeTopicIndex + 1) / topics.length) * 100}%` }}
                    />
                  </div>
                  <div className="mt-1 flex justify-between text-xs text-slate-400">
                    <span>{tr('Chủ đề', 'Topic')} {activeTopicIndex + 1} / {topics.length}</span>
                    <span>{tr('Tổng trọng số', 'Total weight')} {payload?.exam_outline?.total_weight || 0}%</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    stopPlayback();
                    setActiveTopicIndex((prev) => Math.min(topics.length - 1, prev + 1));
                  }}
                  disabled={activeTopicIndex === topics.length - 1}
                  className="rounded-lg border border-white/15 p-2 hover:bg-white/10 disabled:opacity-40"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={stopPlayback}
                  className="rounded-lg border border-white/15 p-2 text-slate-300 hover:bg-white/10"
                >
                  <Square className="h-4 w-4" />
                </button>
                <PlaybackRatePopover
                  value={rate}
                  options={[0.8, 1, 1.25, 1.5]}
                  dark
                  onChange={(value) => {
                    stopPlayback();
                    setRate(value);
                  }}
                />
              </div>
            </div>
          </div>

          {/* Topic Sidebar */}
          <aside className="max-h-[580px] space-y-2 overflow-y-auto pr-1">
            {topics.map((topic, idx) => (
              <button
                key={`${topic.title}-${idx}`}
                type="button"
                onClick={() => {
                  stopPlayback();
                  setActiveTopicIndex(idx);
                }}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  idx === activeTopicIndex
                    ? 'border-primary/40 bg-primary/[0.08] shadow-sm'
                    : 'border-border bg-card hover:bg-muted/50'
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[11px] font-bold text-primary">{tr('CHỦ ĐỀ', 'TOPIC')} {idx + 1}</span>
                  <span className="text-[11px] font-semibold text-muted-foreground">{topic.weight_percent}%</span>
                </div>
                <p className="mt-1 line-clamp-2 text-sm font-semibold">{topic.title}</p>
              </button>
            ))}
          </aside>
        </div>
      ) : (
        /* Standard Topic Matrix View */
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              {(['all', 'high', 'medium', 'low'] as const).map((value) => (
                <button key={value} type="button" onClick={() => setPriority(value)} className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold ${priority === value ? 'bg-primary text-primary-foreground' : 'border border-border hover:bg-muted'}`}>
                  {{ all: tr('Tất cả', 'All'), high: tr('Ưu tiên cao', 'High priority'), medium: tr('Trung bình', 'Medium'), low: tr('Thấp', 'Low') }[value]}
                </button>
              ))}
            </div>
            <button type="button" onClick={() => void save()} disabled={saving} className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-1.5 text-xs font-semibold hover:bg-muted disabled:opacity-50">
              <Save className="h-3.5 w-3.5" />
              {saving ? tr('Đang lưu', 'Saving') : tr('Lưu tiến độ', 'Save progress')}
            </button>
          </div>
          <div className="grid items-stretch gap-3 lg:grid-cols-2">
            {visibleTopics.map((topic) => {
              const originalIndex = topics.indexOf(topic);
              const key = `topic-${originalIndex}`;
              const checked = Boolean(mastered[key]);
              const tone = priorityKey(topic.priority);
              return (
                <article key={key} className={`flex h-[440px] min-h-0 flex-col overflow-hidden rounded-xl border bg-card ${checked ? 'border-emerald-500/30' : 'border-border'}`}>
                  <header className="flex items-start justify-between gap-3 border-b border-border p-4">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${tone === 'high' ? 'bg-rose-500/10 text-rose-600' : tone === 'low' ? 'bg-sky-500/10 text-sky-600' : 'bg-amber-500/10 text-amber-600'}`}>{topic.priority || tr('Trung bình', 'Medium')}</span>
                        <span className="text-xs font-semibold text-primary">{topic.weight_percent || 0}%</span>
                      </div>
                      <h3 className="mt-2 text-sm font-semibold">{topic.title}</h3>
                    </div>
                    <button type="button" onClick={() => setMastered((current) => ({ ...current, [key]: !checked }))} className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${checked ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-border hover:bg-muted'}`} aria-label={checked ? tr('Bỏ đánh dấu đã làm chủ', 'Unmark as mastered') : tr('Đánh dấu đã làm chủ', 'Mark as mastered')}>{checked && <Check className="h-4 w-4" />}</button>
                  </header>
                  <div className="scrollbar-thin grid min-h-0 flex-1 content-start gap-3 overflow-y-auto p-4 text-sm">
                    {[[tr('Cần làm chủ', 'Knowledge to master'), topic.knowledge], [tr('Dạng câu hỏi', 'Question types'), topic.question_types], [tr('Lỗi thường gặp', 'Common errors'), topic.common_errors], [tr('Cách ôn', 'Review method'), topic.review_method], [tr('Tự xác nhận', 'Mastery check'), topic.mastery_check]].filter(([, value]) => value).map(([label, value]) => {
                      const items = splitOutlineItems(String(value));
                      return (
                        <section key={label}>
                          <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</h4>
                          <ul className="mt-1.5 space-y-1.5">
                            {items.map((item, itemIndex) => (
                              <li key={`${label}-${itemIndex}`} className="flex gap-2 leading-relaxed">
                                <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-primary/70" />
                                <span>{item}</span>
                              </li>
                            ))}
                          </ul>
                        </section>
                      );
                    })}
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

function splitLessonSpeech(value: string): string[] {
  const words = value.trim().split(/\s+/).filter(Boolean);
  if (words.length < 12) return value.trim() ? [value.trim()] : [];
  const count = Math.min(4, Math.max(2, Math.ceil(words.length / 42)));
  return Array.from({ length: count }, (_, index) =>
    words.slice(Math.round(index * words.length / count), Math.round((index + 1) * words.length / count)).join(' ')
  ).filter(Boolean);
}

function splitLessonShots(value: string, count: number): string[] {
  const words = value.trim().split(/\s+/).filter(Boolean);
  if (!words.length || count < 1 || words.length < count) return [];
  return Array.from({ length: count }, (_, index) =>
    words.slice(Math.round(index * words.length / count), Math.round((index + 1) * words.length / count)).join(' ')
  );
}

function FiveMinuteLesson({ artifactId, content, payload, outputLanguage }: Pick<Props, 'artifactId' | 'content' | 'payload' | 'outputLanguage'>) {
  const tr = useArtifactTranslation();
  const slides = useMemo(() => {
    const sections = artifactSections(content, payload, tr('Nội dung', 'Content'));
    return payload?.lesson_video?.scenes?.length
      ? payload.lesson_video.scenes
      : payload?.lesson_video?.slides?.length
        ? payload.lesson_video.slides
        : sections.map((section, index) => ({ number: index + 1, title: section.title, message: section.body, bullets: section.items || [], narration: section.body, duration_seconds: 40, visual_cue: '' }));
  }, [content, payload, tr]);
  const [active, setActive] = useState(0);
  const [activeShot, setActiveShot] = useState(0);
  const [activeSpeech, setActiveSpeech] = useState('');
  const [state, setState] = useState<'idle' | 'playing' | 'paused'>('idle');
  const [rate, setRate] = useState(1.08);
  const [positionSeconds, setPositionSeconds] = useState(0);
  const [panelOpen, setPanelOpen] = useState(false);
  const playerRef = useRef<HTMLElement>(null);
  const [playerHeight, setPlayerHeight] = useState(0);
  const shotCounts: number[] = useMemo(() => payload?.lesson_video?.shot_counts || [], [payload?.lesson_video?.shot_counts]);
  const multiShot = shotCounts.length === slides.length && shotCounts.every((count) => count > 0);
  const shotKey = useCallback((sceneIndex: number, shotIndex: number) => multiShot ? `${sceneIndex}:${shotIndex}` : `${sceneIndex}`, [multiShot]);
  const [visualUrls, setVisualUrls] = useState<Record<string, string>>({});
  const [displayedVisualUrl, setDisplayedVisualUrl] = useState('');
  const [visualLoading, setVisualLoading] = useState<string | null>(null);
  const [visualGenerating, setVisualGenerating] = useState<string | null>(null);
  const [visualError, setVisualError] = useState('');
  const playbackTokenRef = useRef(0);
  const utterancesRef = useRef<SpeechSynthesisUtterance[]>([]);
  const speechClockRef = useRef<{
    elapsed: number;
    duration: number;
    length: number;
    hasBoundary: boolean;
    sync: (charIndex: number) => void;
  } | null>(null);
  const visualUrlsRef = useRef<Record<string, string>>({});
  const loadedVisualArtifactRef = useRef<string | null>(null);
  const activeSceneRef = useRef(active);
  activeSceneRef.current = active;
  const current = slides[Math.min(active, Math.max(0, slides.length - 1))];
  const currentShotKey = shotKey(active, activeShot);
  const currentVisualUrl = visualUrls[currentShotKey];
  const totalSeconds = payload?.lesson_video?.total_seconds || slides.reduce((total, slide) => total + (slide.duration_seconds || 40), 0);
  const sceneStarts = useMemo(
    () => slides.map((_, index) => slides.slice(0, index).reduce((total, slide) => total + (slide.duration_seconds || 40), 0)),
    [slides]
  );
  const formatVideoTime = (value: number) => `${Math.floor(value / 60)}:${String(Math.floor(value % 60)).padStart(2, '0')}`;

  useEffect(() => {
    // Retain the last decoded frame while the next image is still loading.
    if (currentVisualUrl) setDisplayedVisualUrl(currentVisualUrl);
  }, [currentVisualUrl]);

  useEffect(() => {
    const player = playerRef.current;
    if (!player) return;
    const observer = new ResizeObserver(() => setPlayerHeight(player.getBoundingClientRect().height));
    observer.observe(player);
    return () => observer.disconnect();
  }, []);

  const regenerateVisual = async (sceneIndex: number, shotIndex: number) => {
    if (!artifactId || visualGenerating !== null) return;
    const key = shotKey(sceneIndex, shotIndex);
    setVisualGenerating(key);
    setVisualError('');
    try {
      if (multiShot) await apiClient.generateStudyArtifactShot(artifactId, sceneIndex, shotIndex);
      else await apiClient.generateStudyArtifactVisual(artifactId, sceneIndex);
      const imageUrl = multiShot
        ? await apiClient.getStudyArtifactShotBlobUrl(artifactId, sceneIndex, shotIndex)
        : await apiClient.getStudyArtifactVisualBlobUrl(artifactId, sceneIndex);
      try {
        const image = new Image();
        image.src = imageUrl;
        await image.decode();
      } catch (error) {
        URL.revokeObjectURL(imageUrl);
        throw error;
      }
      setVisualUrls((currentUrls) => {
        const oldUrl = currentUrls[key];
        if (oldUrl) URL.revokeObjectURL(oldUrl);
        return { ...currentUrls, [key]: imageUrl };
      });
    } catch (error) {
      setVisualError(error instanceof Error ? error.message : tr('Không thể tạo hình minh họa.', 'Could not generate the illustration.'));
    } finally {
      setVisualGenerating(null);
    }
  };

  useEffect(() => () => {
    playbackTokenRef.current += 1;
    speechClockRef.current = null;
    utterancesRef.current = [];
    window.speechSynthesis?.cancel();
    Object.values(visualUrlsRef.current).forEach((url) => URL.revokeObjectURL(url));
  }, []);

  useEffect(() => {
    visualUrlsRef.current = visualUrls;
  }, [visualUrls]);

  useEffect(() => {
    Object.values(visualUrlsRef.current).forEach((url) => URL.revokeObjectURL(url));
    visualUrlsRef.current = {};
    setVisualUrls({});
    setDisplayedVisualUrl('');
    setActive(0);
    setActiveShot(0);
    setActiveSpeech('');
    setVisualError('');
  }, [artifactId]);

  useEffect(() => {
    if (!artifactId || !slides.length || loadedVisualArtifactRef.current === artifactId) return;
    loadedVisualArtifactRef.current = artifactId;
    let cancelled = false;

    const loadVisual = async (sceneIndex: number, shotIndex: number) => {
      if (cancelled) return;
      const key = shotKey(sceneIndex, shotIndex);
      setVisualLoading(key);
      let existingUrl: string | undefined;
      try {
        existingUrl = multiShot
          ? await apiClient.getStudyArtifactShotBlobUrl(artifactId, sceneIndex, shotIndex)
          : await apiClient.getStudyArtifactVisualBlobUrl(artifactId, sceneIndex);
        const image = new Image();
        image.src = existingUrl;
        await image.decode();
        if (cancelled) {
          URL.revokeObjectURL(existingUrl);
          return;
        }
        setVisualUrls((currentUrls) => ({ ...currentUrls, [key]: existingUrl }));
      } catch (error) {
        if (existingUrl) URL.revokeObjectURL(existingUrl);
        if (!cancelled) {
          setVisualError(error instanceof Error ? error.message : tr('Không thể tải hình minh họa của bài giảng.', 'Could not load the lesson illustration.'));
        }
      } finally {
        if (!cancelled) setVisualLoading(null);
      }
    };

    void (async () => {
      const initialScene = Math.min(activeSceneRef.current, Math.max(0, slides.length - 1));
      const orderedScenes = [initialScene, ...slides.map((_, index) => index).filter((index) => index !== initialScene)];
      const pending = orderedScenes.flatMap((sceneIndex) =>
        Array.from({ length: multiShot ? shotCounts[sceneIndex] : 1 }, (_, shotIndex) => ({ sceneIndex, shotIndex }))
      );
      // Warm up upcoming frames without serializing every image request.
      await Promise.all(Array.from({ length: 3 }, async () => {
        while (!cancelled && pending.length) {
          const next = pending.shift();
          if (next) await loadVisual(next.sceneIndex, next.shotIndex);
        }
      }));
    })();

    return () => {
      cancelled = true;
      loadedVisualArtifactRef.current = null;
    };
  }, [artifactId, slides, tr, multiShot, shotCounts, shotKey]);

  useEffect(() => {
    if (state !== 'playing') return;
    let lastTick = performance.now();
    const timer = window.setInterval(() => {
      const now = performance.now();
      const clock = speechClockRef.current;
      if (clock) {
        clock.elapsed += (now - lastTick) / 1000;
        // Some browser voices never emit word boundaries. Keep their imagery
        // moving using the remaining scene duration, without interrupting speech.
        if (!clock.hasBoundary && clock.elapsed >= 0.6) {
          clock.sync(Math.min(clock.length - 1, clock.elapsed * rate / clock.duration * clock.length));
        }
      }
      lastTick = now;
    }, 80);
    return () => window.clearInterval(timer);
  }, [rate, state, totalSeconds]);

  const stop = () => {
    playbackTokenRef.current += 1;
    speechClockRef.current = null;
    utterancesRef.current = [];
    window.speechSynthesis?.cancel();
    setState('idle');
  };

  const playFrom = async (slideIndex: number, startShotIndex = 0) => {
    if (!slides.length || !('speechSynthesis' in window)) return;
    const token = ++playbackTokenRef.current;
    speechClockRef.current = null;
    utterancesRef.current = [];
    window.speechSynthesis.cancel();
    const voices = await loadSpeechVoices();
    if (token !== playbackTokenRef.current) return;
    const lessonScript = slides.map((slide) => slide.narration || [slide.title, slide.message, ...(slide.bullets || [])].filter(Boolean).join(' ')).join(' ');
    const languageAnalysis = analyzeSpeechLanguages(lessonScript);
    const requestedLanguage = outputLanguage === 'vi' ? 'vi-VN' : outputLanguage === 'en' ? 'en-US' : languageAnalysis.dominantLanguage;
    const availableVoices = outputLanguage
      ? voices.filter((voice) => voice.lang.toLowerCase().startsWith(outputLanguage))
      : voices;
    const presenterVoice = selectSpeechPersona(
      availableVoices,
      requestedLanguage,
      0,
      !outputLanguage && languageAnalysis.mixed
    );
    const queue: Array<{
      utterance: SpeechSynthesisUtterance;
      sceneIndex: number;
      firstShot: number;
      speechParts: string[];
      offsets: number[];
      startOffset: number;
      fullLength: number;
    }> = [];
    slides.slice(slideIndex).forEach((slide, relativeIndex) => {
      const sceneIndex = slideIndex + relativeIndex;
      const narration = slide.narration || [slide.message, ...(slide.bullets || [])].filter(Boolean).join('. ');
      const textToSpeak = narration || slide.title;
      const sceneText = multiShot ? textToSpeak.trim() : stripSpeechMarkdown(textToSpeak);
      if (!sceneText) return;
      const speechParts = multiShot ? splitLessonShots(sceneText, shotCounts[sceneIndex]) : splitLessonSpeech(sceneText);
      if (!speechParts.length) return;
      const firstShot = relativeIndex === 0 ? Math.min(startShotIndex, speechParts.length - 1) : 0;
      const offsets = speechParts.map((_, index) =>
        speechParts.slice(0, index).reduce((length, part) => length + part.length + 1, 0)
      );
      // Image beats are visual boundaries, not speech boundaries. Read each
      // scene as one utterance so changing images cannot cut a sentence in two.
      const utterance = new SpeechSynthesisUtterance(speechParts.slice(firstShot).join(' '));
      utterance.lang = presenterVoice?.lang || requestedLanguage;
      utterance.rate = rate;
      utterance.pitch = 1.0;
      if (presenterVoice) utterance.voice = presenterVoice;
      queue.push({ utterance, sceneIndex, firstShot, speechParts, offsets,
        startOffset: offsets[firstShot], fullLength: speechParts.join(' ').length });
    });

    utterancesRef.current = queue.map(({ utterance }) => utterance);
    queue.forEach(({ utterance, sceneIndex, firstShot, speechParts, offsets, startOffset, fullLength }, queueIndex) => {
      let spokenChar = startOffset;
      const sync = (charIndex: number) => {
        if (token !== playbackTokenRef.current) return;
        spokenChar = Math.max(spokenChar, Math.min(fullLength - 1, startOffset + charIndex));
        const shotIndex = offsets.reduce((found, offset, index) => offset <= spokenChar ? index : found, firstShot);
        setActiveShot(shotIndex);
        setActiveSpeech(speechParts[shotIndex]);
        setPositionSeconds((sceneStarts[sceneIndex] || 0) +
          spokenChar / fullLength * (slides[sceneIndex]?.duration_seconds || 40));
      };
      utterance.onstart = () => {
        if (token !== playbackTokenRef.current) return;
        setState('playing');
        setActive(sceneIndex);
        speechClockRef.current = { elapsed: 0,
          duration: (slides[sceneIndex]?.duration_seconds || 40) * (fullLength - startOffset) / fullLength,
          length: utterance.text.length, hasBoundary: false, sync };
        sync(0);
      };
      utterance.onboundary = (event) => {
        if (token !== playbackTokenRef.current || !speechClockRef.current) return;
        // A lone sentence-start event at zero does not provide usable timing.
        if (event.charIndex <= 0) return;
        speechClockRef.current.hasBoundary = true;
        sync(event.charIndex);
      };
      utterance.onend = () => {
        if (token !== playbackTokenRef.current) return;
        sync(utterance.text.length);
        speechClockRef.current = null;
        if (queueIndex === queue.length - 1) {
          utterancesRef.current = [];
          setPositionSeconds(totalSeconds);
          setState('idle');
        }
      };
      utterance.onerror = (event) => {
        if (token !== playbackTokenRef.current) return;
        if (event.error === 'canceled' || event.error === 'interrupted') return;
        if (queueIndex === queue.length - 1) {
          speechClockRef.current = null;
          utterancesRef.current = [];
          setState('idle');
        }
      };
      window.speechSynthesis.speak(utterance);
    });

    if (!queue.length) return;
    setState('playing');
  };

  const seekTo = (seconds: number) => {
    stop();
    const clamped = Math.max(0, Math.min(totalSeconds, seconds));
    const sceneIndex = sceneStarts.reduce(
      (found, start, index) => (start <= clamped ? index : found),
      0
    );
    setPositionSeconds(clamped);
    setActive(sceneIndex);
    if (multiShot) {
      const count = shotCounts[sceneIndex];
      const duration = slides[sceneIndex]?.duration_seconds || 40;
      const shotIndex = Math.min(count - 1, Math.floor((clamped - sceneStarts[sceneIndex]) / duration * count));
      const narration = slides[sceneIndex]?.narration || slides[sceneIndex]?.message || slides[sceneIndex]?.title || '';
      setActiveShot(shotIndex);
      setActiveSpeech(splitLessonShots(narration, count)[shotIndex] || '');
    } else {
      setActiveShot(0);
      setActiveSpeech('');
    }
  };

  if (!current) return <SectionCards content={content} payload={payload} variant="default" />;

  return (
    <div className="space-y-3">
      {visualError && (
        <div className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {visualError}
        </div>
      )}

      <div className={`grid items-start overflow-hidden transition-[grid-template-columns] duration-300 ${panelOpen ? 'gap-4 xl:grid-cols-[minmax(0,1fr)_300px]' : 'gap-0 xl:grid-cols-[minmax(0,1fr)_0px]'}`}>
        <section ref={playerRef} className="self-start overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 text-white shadow-2xl">
          <div className="relative aspect-video overflow-hidden bg-slate-900">
            {Object.entries(visualUrls).map(([key, url]) => (
              <img
                key={url}
                src={url}
                alt={`${tr('Minh họa cho', 'Illustration for')} ${slides[Number(key.split(':')[0])]?.title || ''}`}
                aria-hidden={url !== displayedVisualUrl}
                className={`absolute inset-0 h-full w-full object-cover transition-opacity duration-300 ease-in-out motion-reduce:transition-none ${url === displayedVisualUrl ? 'opacity-100' : 'opacity-0'}`}
              />
            ))}
            {!displayedVisualUrl && (visualLoading === currentShotKey || visualGenerating === currentShotKey) ? (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-slate-900 text-slate-300">
                <LoaderCircle className="h-8 w-8 animate-spin text-sky-400" />
                <p className="text-sm font-semibold">{tr('Đang tải hình minh họa của cảnh', 'Loading illustration for scene')} {active + 1}</p>
              </div>
            ) : !displayedVisualUrl ? (
              <div className="absolute inset-0 opacity-20" style={{ backgroundImage: 'linear-gradient(rgba(148,163,184,.12) 1px, transparent 1px), linear-gradient(90deg, rgba(148,163,184,.12) 1px, transparent 1px)', backgroundSize: '28px 28px' }} />
            ) : null}
            <div className="absolute right-5 top-5 z-10 flex items-center gap-2">
              <button type="button" onClick={() => setPanelOpen((open) => !open)} className="flex h-8 w-8 items-center justify-center rounded border border-white/20 bg-black/60 text-white hover:bg-slate-800" title={panelOpen ? tr('Thu gọn khung cảnh', 'Hide scene panel') : tr('Mở khung cảnh', 'Show scene panel')} aria-label={panelOpen ? tr('Thu gọn khung cảnh', 'Hide scene panel') : tr('Mở khung cảnh', 'Show scene panel')} aria-controls="lesson-scene-panel" aria-expanded={panelOpen}>
                {panelOpen ? <PanelRightClose className="h-4 w-4" /> : <PanelRightOpen className="h-4 w-4" />}
              </button>
              {visualLoading !== null && visualLoading !== currentShotKey && (
                <span className="hidden items-center gap-1.5 rounded-full border border-white/15 bg-black/50 px-3 py-1 text-xs font-semibold text-slate-200 sm:inline-flex">
                  <LoaderCircle className="h-3.5 w-3.5 animate-spin text-sky-300" /> {tr('Tải ảnh', 'Loading image')}
                </span>
              )}
              {artifactId && currentVisualUrl && (
                <button
                  type="button"
                  onClick={() => void regenerateVisual(active, activeShot)}
                  disabled={visualGenerating !== null}
                  className="flex h-8 w-8 items-center justify-center rounded border border-white/20 bg-black/60 text-white hover:bg-slate-800 disabled:opacity-50"
                  title={tr('Tạo ảnh AI mới cho cảnh này', 'Generate a new AI image for this scene')}
                  aria-label={tr('Tạo ảnh AI mới cho cảnh này', 'Generate a new AI image for this scene')}
                >
                  {visualGenerating === currentShotKey ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}
                </button>
              )}
            </div>
            {!displayedVisualUrl && visualLoading !== currentShotKey && visualGenerating !== currentShotKey && (
              <div className="absolute inset-0 flex items-center justify-center" aria-hidden="true">
                <GraduationCap className="h-16 w-16 text-slate-500" />
              </div>
            )}
            {!currentVisualUrl && visualLoading !== currentShotKey && visualGenerating !== currentShotKey && artifactId && (
              <button
                type="button"
                onClick={() => void regenerateVisual(active, activeShot)}
                className="absolute bottom-4 right-4 z-20 flex h-9 items-center gap-2 rounded border border-white/25 bg-slate-950/85 px-3 text-xs font-semibold text-white hover:bg-slate-800"
                title={tr('Tạo lại hình minh họa cho cảnh này', 'Regenerate this scene illustration')}
                aria-label={tr('Tạo lại hình minh họa cho cảnh này', 'Regenerate this scene illustration')}
              >
                <RotateCcw className="h-4 w-4" />
                {tr('Tạo hình', 'Generate image')}
              </button>
            )}
          </div>
          <div className="border-t border-white/10 bg-slate-950/80 p-4">
            <div className="flex flex-wrap items-center gap-2 sm:flex-nowrap sm:gap-3">
              <button
                type="button"
                onClick={() => {
                  if (state === 'playing') {
                    window.speechSynthesis.pause();
                    setState('paused');
                  } else if (state === 'paused') {
                    window.speechSynthesis.resume();
                    setState('playing');
                  } else {
                    void playFrom(active, activeShot);
                  }
                }}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-lg transition hover:scale-105"
                aria-label={state === 'playing' ? tr('Tạm dừng bài giảng', 'Pause lesson') : tr('Phát bài giảng', 'Play lesson')}
              >
                {state === 'playing' ? <Pause className="h-5 w-5" /> : <Play className="ml-0.5 h-5 w-5" />}
              </button>
              <button type="button" onClick={() => seekTo(sceneStarts[Math.max(0, active - 1)] || 0)} disabled={active === 0} className="rounded-lg border border-white/15 p-2 hover:bg-white/10 disabled:opacity-40" aria-label={tr('Cảnh trước', 'Previous scene')}>
                <ChevronLeft className="h-4 w-4" />
              </button>
              <div className="order-last min-w-0 basis-full sm:order-none sm:flex-1 sm:basis-auto">
                <input
                  type="range"
                  min={0}
                  max={Math.max(1, totalSeconds)}
                  step={1}
                  value={Math.min(positionSeconds, totalSeconds)}
                  onChange={(event) => seekTo(Number(event.target.value))}
                  className="h-2 w-full cursor-pointer accent-primary"
                  aria-label={tr('Tua bài giảng video', 'Seek video lesson')}
                />
                <div className="mt-1 flex justify-between text-xs text-slate-400">
                  <span>{formatVideoTime(positionSeconds)}</span>
                  <span>{formatVideoTime(totalSeconds)}</span>
                </div>
              </div>
              <button type="button" onClick={() => seekTo(sceneStarts[Math.min(slides.length - 1, active + 1)] || 0)} disabled={active === slides.length - 1} className="rounded-lg border border-white/15 p-2 hover:bg-white/10 disabled:opacity-40" aria-label={tr('Cảnh tiếp theo', 'Next scene')}>
                <ChevronRight className="h-4 w-4" />
              </button>
              <button type="button" onClick={stop} className="rounded-lg border border-white/15 p-2 text-slate-300 hover:bg-white/10" aria-label={tr('Dừng bài giảng', 'Stop lesson')}>
                <Square className="h-4 w-4" />
              </button>
              <PlaybackRatePopover
                value={rate}
                options={[0.75, 1.08, 1.25, 1.5, 2]}
                dark
                onChange={(value) => {
                  stop();
                  setRate(value);
                }}
              />
            </div>
          </div>
        </section>
        <aside
          id="lesson-scene-panel"
          aria-hidden={!panelOpen}
          style={playerHeight ? { '--lesson-player-height': `${playerHeight}px` } as React.CSSProperties : undefined}
          className={`scrollbar-thin min-w-0 overscroll-contain pr-1 transition-[max-height,opacity,transform] duration-300 ${panelOpen ? 'max-h-[min(50vh,420px)] overflow-y-auto opacity-100 translate-x-0 xl:max-h-[var(--lesson-player-height)]' : 'max-h-0 overflow-hidden opacity-0 translate-x-full'}`}
        >
          <div className="space-y-3">
          {state !== 'idle' && activeSpeech && (
            <div className="rounded-lg border border-primary/30 bg-primary/5 p-3" aria-hidden={!panelOpen}>
              <p className="text-xs font-semibold text-primary">{tr('Đoạn lời dẫn hiện tại', 'Current narration segment')}</p>
              <p className="mt-2 whitespace-pre-line break-words text-sm leading-relaxed">{activeSpeech}</p>
            </div>
          )}
          {slides.map((slide, index) => (
            <div key={`${slide.title}-${index}`} className="border-b border-border pb-3 last:border-b-0">
              <button
                type="button"
                tabIndex={panelOpen ? 0 : -1}
                onClick={() => seekTo(sceneStarts[index] || 0)}
                className={`w-full rounded border px-3 py-2 text-left transition ${index === active ? 'border-primary/40 bg-primary/[0.08]' : 'border-border bg-card hover:bg-muted/50'}`}
              >
                <span className="text-[11px] font-bold text-primary">{tr('CẢNH', 'SCENE')} {index + 1}</span>
                <p className="mt-1 line-clamp-2 text-sm font-semibold">{slide.title}</p>
                <p className="mt-1 text-xs text-muted-foreground">{formatVideoTime(sceneStarts[index] || 0)} · {slide.duration_seconds || 40} {tr('giây', 'seconds')}</p>
              </button>
              <p className="mt-2 whitespace-pre-line break-words px-3 text-sm leading-relaxed text-muted-foreground">
                {slide.narration || [slide.message, ...(slide.bullets || [])].filter(Boolean).join('\n')}
              </p>
              {multiShot && (
                <div className="mt-2 grid grid-cols-2 gap-2">
                  {Array.from({ length: shotCounts[index] }, (_, shotIndex) => {
                    const imageUrl = visualUrls[shotKey(index, shotIndex)];
                    const selected = index === active && shotIndex === activeShot;
                    return (
                      <button
                        key={shotIndex}
                        type="button"
                        tabIndex={panelOpen ? 0 : -1}
                        onClick={() => seekTo((sceneStarts[index] || 0) + ((shotIndex + 0.25) / shotCounts[index]) * (slide.duration_seconds || 40))}
                        className={`overflow-hidden rounded border text-left transition ${selected ? 'border-primary ring-1 ring-primary' : 'border-border hover:border-primary/60'}`}
                        aria-label={`${tr('Cảnh', 'Scene')} ${index + 1}, ${tr('hình', 'image')} ${shotIndex + 1}`}
                        aria-current={selected ? 'true' : undefined}
                      >
                        <div className="aspect-video bg-muted">
                          {imageUrl && <img src={imageUrl} alt="" loading="lazy" className="h-full w-full object-cover" />}
                        </div>
                        <span className="block px-2 py-1 text-[11px] font-medium text-muted-foreground">
                          {tr('Hình', 'Image')} {shotIndex + 1}/{shotCounts[index]}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          ))}
          </div>
        </aside>
      </div>
    </div>
  );
}

function SocraticTutor({ content, payload }: Pick<Props, 'content' | 'payload'>) {
  const tr = useArtifactTranslation();
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  const questions =
    payload?.questions?.length
      ? payload.questions
      : sections.map((section) => {
          const values = [section.body || '', ...(section.items || [])].filter(Boolean);
          return {
            goal: section.title,
            question: values.find((value) => value.includes('?')) || section.title,
            hint: values.find((value) => !value.includes('?')) || '',
          };
        });
  const [index, setIndex] = useState(0);
  const [showHint, setShowHint] = useState(false);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const current = questions[Math.min(index, Math.max(0, questions.length - 1))];
  const answer = answers[index] || '';

  if (!current) return markdown(content, 'rounded-xl border border-border bg-card p-4');

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>{tr('Bước', 'Step')} {index + 1}/{questions.length}</span>
        <span>{current.goal}</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-muted">
        <div className="h-full bg-primary transition-[width]" style={{ width: `${((index + 1) / questions.length) * 100}%` }} />
      </div>
      <section className="rounded-xl border border-border bg-card p-5">
        <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
          <BookOpenCheck className="h-5 w-5" />
        </div>
        <h3 className="text-base font-semibold leading-relaxed">{current.question}</h3>
        <textarea
          value={answer}
          onChange={(event) =>
            setAnswers((currentAnswers) => ({ ...currentAnswers, [index]: event.target.value }))
          }
          placeholder={tr('Viết suy nghĩ của bạn trước khi xem gợi ý...', 'Write your reasoning before viewing the hint...')}
          className="mt-4 h-32 w-full resize-none rounded-lg border border-border bg-background px-3 py-2.5 text-sm outline-none focus:border-primary/50"
        />
        {showHint && current.hint && (
          <div className="mt-3 flex gap-2 rounded-lg border border-amber-500/25 bg-amber-500/10 p-3 text-sm text-muted-foreground">
            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <span>{current.hint}</span>
          </div>
        )}
      </section>
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => {
            setIndex((value) => Math.max(0, value - 1));
            setShowHint(false);
          }}
          disabled={index === 0}
          className="flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-sm font-semibold disabled:opacity-40"
        >
          <ChevronLeft className="h-4 w-4" />
          {tr('Trước', 'Previous')}
        </button>
        <button
          type="button"
          onClick={() => setShowHint((value) => !value)}
          className="flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-sm font-semibold hover:bg-muted"
        >
          {showHint ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          {showHint ? tr('Ẩn gợi ý', 'Hide hint') : tr('Xem gợi ý', 'View hint')}
        </button>
        <button
          type="button"
          onClick={() => {
            setIndex((value) => Math.min(questions.length - 1, value + 1));
            setShowHint(false);
          }}
          disabled={index >= questions.length - 1}
          className="flex items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-40"
        >
          {tr('Tiếp', 'Next')}
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}

function MockExam({ content, payload, initialProgress, onProgress }: Pick<Props, 'content' | 'payload' | 'initialProgress' | 'onProgress'>) {
  const tr = useArtifactTranslation();
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  const answerPattern = /đáp án|lời giải|hướng dẫn chấm|answer key/i;
  const answerStart = sections.findIndex((section) => answerPattern.test(section.title));
  const examSections = payload?.exam?.instructions?.length
    ? payload.exam.instructions
    : sections.slice(0, answerStart < 0 ? sections.length : answerStart);
  const answerSections = payload?.exam?.answer_sections?.length
    ? payload.exam.answer_sections
    : (answerStart < 0 ? [] : sections.slice(answerStart));
  const rawQuestions = payload?.exam?.questions?.length
    ? payload.exam.questions
    : examSections.filter((section) => /\bcâu\s*\d+|\bquestion\s*\d+/i.test(section.title));
  const questions = rawQuestions.map((question, index) => {
    if ('type' in question) return question;
    const options = (question.items || []).flatMap((item) => {
      const match = item.match(/^\s*([A-D])\s*[.)\-:]\s*(.+)$/i);
      return match ? [{ key: match[1].toUpperCase(), text: match[2] }] : [];
    });
    return {
      id: `question-${index + 1}`,
      number: index + 1,
      type: options.length >= 2 ? 'multiple_choice' as const : 'essay' as const,
      section: options.length >= 2 ? tr('Phần I - Trắc nghiệm', 'Part I - Multiple choice') : tr('Phần II - Tự luận', 'Part II - Essay'),
      title: question.title,
      prompt: question.body || '',
      points: null,
      options,
      correct_option: '',
      explanation: '',
    };
  });
  const durationMinutes = payload?.exam?.duration_minutes || 45;
  const totalSeconds = durationMinutes * 60;
  const [remainingSeconds, setRemainingSeconds] = useState(
    Number(initialProgress?.remaining_seconds ?? totalSeconds)
  );
  const [running, setRunning] = useState(false);
  const [submitted, setSubmitted] = useState(Boolean(initialProgress?.submitted));
  const [answers, setAnswers] = useState<Record<string, string>>(initialProgress?.answers || {});
  const [saving, setSaving] = useState(false);
  const answerKeyRef = useRef<HTMLDivElement>(null);
  const answeredCount = questions.filter((question) => Boolean(answers[question.id]?.trim())).length;
  const gradedChoiceQuestions = questions.filter((question) => question.type === 'multiple_choice' && question.correct_option);
  const correctChoiceCount = gradedChoiceQuestions.filter((question) => answers[question.id] === question.correct_option).length;
  const hasAnswerKey = answerSections.length > 0 || questions.some((question) => question.correct_option || question.explanation);

  useEffect(() => {
    if (!running || remainingSeconds <= 0) return;
    const timer = window.setInterval(
      () => setRemainingSeconds((value) => Math.max(0, value - 1)),
      1000
    );
    return () => window.clearInterval(timer);
  }, [remainingSeconds, running]);

  useEffect(() => {
    if (remainingSeconds === 0) setRunning(false);
  }, [remainingSeconds]);

  const timeLabel = `${String(Math.floor(remainingSeconds / 60)).padStart(2, '0')}:${String(remainingSeconds % 60).padStart(2, '0')}`;
  const saveExam = async (shouldSubmit: boolean) => {
    setSaving(true);
    try {
      await onProgress?.({
        kind: 'mock_exam',
        answers,
        remaining_seconds: remainingSeconds,
        submitted: shouldSubmit,
        submitted_at: shouldSubmit ? new Date().toISOString() : initialProgress?.submitted_at,
      });
      if (shouldSubmit) {
        setSubmitted(true);
        setRunning(false);
        window.setTimeout(() => answerKeyRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80);
      }
    } catch {
      return;
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border bg-background/95 p-3 shadow-sm backdrop-blur">
        <div className="flex items-center gap-2">
          <Clock3 className="h-4 w-4 text-primary" />
          <span className={`font-mono text-base font-bold ${remainingSeconds <= 300 ? 'text-red-500' : ''}`}>
            {timeLabel}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setRunning((value) => !value)}
            disabled={remainingSeconds === 0}
            className="rounded-lg border border-border px-3 py-1.5 text-sm font-semibold hover:bg-muted disabled:opacity-50"
          >
            {running ? tr('Tạm dừng', 'Pause') : remainingSeconds === totalSeconds ? tr('Bắt đầu làm bài', 'Start exam') : tr('Tiếp tục', 'Continue')}
          </button>
          <button
            type="button"
            onClick={() => {
              setRunning(false);
              setRemainingSeconds(totalSeconds);
              setAnswers({});
              setSubmitted(false);
            }}
            className="rounded-lg border border-border p-2 text-muted-foreground hover:bg-muted"
            aria-label={tr('Làm lại đề thi', 'Restart exam')}
            title={tr('Làm lại', 'Restart')}
          >
            <RotateCcw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {submitted && (
        <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-500/25 bg-emerald-500/[0.07] p-4">
          <div>
            <h3 className="text-sm font-semibold text-emerald-700 dark:text-emerald-300">{tr('Đã nộp bài', 'Exam submitted')}</h3>
            <p className="mt-0.5 text-xs text-muted-foreground">
              {tr('Đã làm', 'Answered')} {answeredCount}/{questions.length} {tr('câu', 'questions')}
              {gradedChoiceQuestions.length > 0 ? ` · ${tr('Đúng', 'Correct')} ${correctChoiceCount}/${gradedChoiceQuestions.length} ${tr('câu trắc nghiệm', 'multiple-choice questions')}` : ''}.
            </p>
          </div>
          <button
            type="button"
            onClick={() => answerKeyRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            <Eye className="h-4 w-4" />
            {tr('Xem đáp án và hướng dẫn chấm', 'View answers and grading guide')}
          </button>
        </section>
      )}

      <section className="rounded-xl border border-border bg-card p-5">
        <div className="mb-4 flex flex-wrap items-center gap-2 border-b border-border pb-3 text-xs text-muted-foreground">
          <span>{durationMinutes} {tr('phút', 'minutes')}</span>
          <span>•</span>
          <span>{payload?.exam?.total_points || 10} {tr('điểm', 'points')}</span>
          <span>•</span>
          <span>{questions.length || examSections.length} {tr('câu/mục', 'questions/sections')}</span>
        </div>
        {(questions.length ? examSections.filter((section) => !/\bcâu\s*\d+|\bquestion\s*\d+/i.test(section.title)) : []).map((section, index) => (
          <div key={`${section.title}-${index}`} className="border-b border-border py-4 first:pt-0 last:border-0 last:pb-0">
            <h3 className="text-base font-semibold">{section.title}</h3>
            {section.body && <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{section.body}</p>}
            {(section.items || []).map((item, itemIndex) => (
              <p key={itemIndex} className="mt-2 text-sm leading-relaxed text-muted-foreground">
                {itemIndex + 1}. {item}
              </p>
            ))}
          </div>
        ))}
      </section>

      <div className="space-y-3">
        {questions.map((question, index) => {
          const key = question.id || `question-${index + 1}`;
          const selectedOption = answers[key] || '';
          const previousSection = index > 0 ? questions[index - 1].section : undefined;
          const showSectionHeading = Boolean(question.section && question.section !== previousSection);
          return (
            <div key={key} className="space-y-2">
            {showSectionHeading && (
              <div className="flex items-center gap-3 py-1">
                <span className="h-px flex-1 bg-border" />
                <h2 className="text-sm font-bold uppercase text-primary">{question.section}</h2>
                <span className="h-px flex-1 bg-border" />
              </div>
            )}
            <section className="rounded-xl border border-border bg-card p-4">
              <div className="flex items-start gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-xs font-bold text-primary">
                  {index + 1}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-semibold">{inlineMarkdown(question.title)}</h3>
                    <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
                      {question.type === 'multiple_choice' ? tr('Trắc nghiệm', 'Multiple choice') : tr('Tự luận', 'Essay')}
                    </span>
                    {question.points != null && <span className="text-xs text-muted-foreground">{question.points} {tr('điểm', 'points')}</span>}
                  </div>
                  {question.prompt && compactMarkdown(question.prompt, 'mt-2')}
                </div>
              </div>
              {question.type === 'multiple_choice' ? (
                <div className="mt-4 space-y-2.5">
                  {(question.options || []).map((option) => {
                    const selected = selectedOption === option.key;
                    const correct = submitted && question.correct_option === option.key;
                    const wrong = submitted && selected && question.correct_option && !correct;
                    return (
                      <button
                        key={option.key}
                        type="button"
                        disabled={submitted}
                        onClick={() => setAnswers((current) => ({ ...current, [key]: option.key }))}
                        className={`flex w-full items-start gap-3 rounded-xl border px-3.5 py-3 text-left text-sm leading-relaxed transition ${correct
                          ? 'border-emerald-500 bg-emerald-500/10'
                          : wrong
                            ? 'border-rose-500 bg-rose-500/10'
                            : selected
                              ? 'border-primary bg-primary/10'
                              : 'border-border bg-background hover:bg-muted/60'}`}
                      >
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-current/30 text-xs font-bold">{option.key}</span>
                        {inlineMarkdown(option.text, 'min-w-0 flex-1 whitespace-normal')}
                      </button>
                    );
                  })}
                </div>
              ) : (
                <textarea
                  value={answers[key] || ''}
                  onChange={(event) => setAnswers((current) => ({ ...current, [key]: event.target.value }))}
                  disabled={submitted}
                  placeholder={tr('Trình bày câu trả lời, lập luận và các bước giải...', 'Write your answer, reasoning, and solution steps...')}
                  className="mt-3 h-32 w-full resize-y rounded-lg border border-border bg-background p-3 text-sm leading-relaxed outline-none focus:border-primary/50 disabled:opacity-70"
                />
              )}
              {submitted && (question.correct_option || question.explanation) && (
                <div className="mt-3 rounded-lg border border-emerald-500/20 bg-emerald-500/[0.06] p-3 text-sm leading-relaxed">
                  {question.correct_option && <p className="font-semibold text-emerald-700 dark:text-emerald-300">{tr('Đáp án', 'Answer')}: {question.correct_option}</p>}
                  {question.explanation && compactMarkdown(question.explanation, 'mt-1')}
                </div>
              )}
            </section>
            </div>
          );
        })}
      </div>

      {submitted && (
        <section ref={answerKeyRef} className="scroll-mt-20 overflow-hidden rounded-xl border border-emerald-500/25 bg-card">
          <div className="flex items-center gap-2 border-b border-emerald-500/20 bg-emerald-500/[0.07] px-4 py-3">
            <BookOpenCheck className="h-4 w-4 text-emerald-600" />
            <h2 className="text-sm font-semibold text-emerald-700 dark:text-emerald-300">{tr('Đáp án và hướng dẫn chấm', 'Answers and grading guide')}</h2>
          </div>
          <div className="p-4">
            {answerSections.length > 0 ? (
              answerSections.map((section, index) => (
                <div key={`${section.title}-${index}`} className="mb-4 last:mb-0">
                  <h3 className="text-sm font-semibold text-primary">{section.title}</h3>
                  {section.body && compactMarkdown(section.body, 'mt-2')}
                  {(section.items || []).map((item, itemIndex) => (
                    <div key={itemIndex} className="mt-1 flex items-start gap-2 text-sm text-muted-foreground">
                      <span aria-hidden="true">•</span>
                      {compactMarkdown(item, 'min-w-0 flex-1')}
                    </div>
                  ))}
                </div>
              ))
            ) : hasAnswerKey ? (
              <p className="text-sm text-muted-foreground">{tr('Đáp án đúng và giải thích đã được hiển thị ngay dưới từng câu hỏi.', 'Correct answers and explanations are shown below each question.')}</p>
            ) : (
              <p className="text-sm text-amber-700 dark:text-amber-300">{tr('Kết quả này chưa có đáp án từ AI. Hãy tạo lại đề để nhận đầy đủ đáp án và hướng dẫn chấm.', 'This result has no AI answer key. Regenerate the exam to receive complete answers and grading guidance.')}</p>
            )}
          </div>
        </section>
      )}
      <div className="sticky bottom-0 flex justify-end gap-2 rounded-xl border border-border bg-background/95 p-3 shadow-lg backdrop-blur">
        <button
          type="button"
          onClick={() => void saveExam(false)}
          disabled={saving || submitted}
          className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm font-semibold hover:bg-muted disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          {tr('Lưu bài nháp', 'Save draft')}
        </button>
        <button
          type="button"
          onClick={() => void saveExam(true)}
          disabled={saving || submitted}
          className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-50"
        >
          {submitted ? tr('Đã nộp bài', 'Submitted') : tr('Nộp bài và xem đáp án', 'Submit and view answers')}
        </button>
      </div>
    </div>
  );
}

function CaseStudyView({ content, payload, initialProgress, onProgress }: Pick<Props, 'content' | 'payload' | 'initialProgress' | 'onProgress'>) {
  const tr = useArtifactTranslation();
  const sections = artifactSections(content, payload, tr('Nội dung', 'Content'));
  const casePayload = payload?.case;
  const contextSections = casePayload?.context?.length
    ? casePayload.context
    : sections.filter((section) => /bối cảnh|tình huống|context/i.test(section.title));
  const evidenceSections = casePayload?.evidence?.length
    ? casePayload.evidence
    : sections.filter((section) => /dữ kiện|thông tin|evidence|data/i.test(section.title));
  const taskSections = casePayload?.tasks?.length
    ? casePayload.tasks
    : sections.filter((section) => /nhiệm vụ|câu hỏi|task|question/i.test(section.title));
  const hintSections = casePayload?.hints?.length
    ? casePayload.hints
    : sections.filter((section) => /gợi ý|hint/i.test(section.title));
  const directHintSections = hintSections.map((section) => {
    const values = [section.body || '', ...(section.items || [])];
    const pointsToSource = values.some((value) => /\b(chunk|đoạn nguồn|xem nguồn|đọc lại nguồn)\b/i.test(value));
    return pointsToSource
      ? {
          ...section,
          body: tr('Xác định dữ kiện ảnh hưởng trực tiếp đến quyết định, rồi so sánh từng phương án theo tiêu chí đánh giá.', 'Identify evidence that directly affects the decision, then compare each option against the assessment criteria.'),
          items: [
            tr('Nêu rõ giả định bạn đang sử dụng trước khi kết luận.', 'State your assumptions before reaching a conclusion.'),
            tr('Loại phương án mâu thuẫn với ít nhất một dữ kiện của tình huống.', 'Eliminate options that conflict with at least one case fact.'),
          ],
        }
      : section;
  });
  const rubricSections = casePayload?.rubric?.length
    ? casePayload.rubric
    : sections.filter((section) => /tiêu chí|rubric|chấm/i.test(section.title));
  const [response, setResponse] = useState(String(initialProgress?.response || ''));
  const [checkedCriteria, setCheckedCriteria] = useState<Record<string, boolean>>(initialProgress?.checked_criteria || {});
  const [showHints, setShowHints] = useState(false);
  const [saving, setSaving] = useState(false);

  const saveProgress = async () => {
    setSaving(true);
    try {
      await onProgress?.({
        kind: 'case_study',
        response,
        checked_criteria: checkedCriteria,
        updated_at: new Date().toISOString(),
      });
    } catch {
      return;
    } finally {
      setSaving(false);
    }
  };

  const renderSections = (items: ArtifactSection[], accent = false) => items.map((section, index) => (
    <section key={`${section.title}-${index}`} className={`rounded-xl border p-4 ${accent ? 'border-primary/20 bg-primary/[0.04]' : 'border-border bg-card'}`}>
      <h3 className="text-sm font-semibold">{section.title}</h3>
      {section.body && <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{section.body}</p>}
      {(section.items || []).length > 0 && (
        <ul className="mt-2 space-y-1.5 text-sm text-muted-foreground">
          {(section.items || []).map((item, itemIndex) => <li key={itemIndex}>• {item}</li>)}
        </ul>
      )}
    </section>
  ));

  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1.25fr)_minmax(300px,.75fr)]">
      <div className="space-y-3">
        {renderSections(contextSections, true)}
        {renderSections(evidenceSections)}
        {renderSections(taskSections)}
        <section className="rounded-xl border border-border bg-card p-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold">{tr('Bài phân tích của bạn', 'Your analysis')}</h3>
              <p className="mt-0.5 text-xs text-muted-foreground">{tr('Nêu quyết định, lập luận và dẫn chứng từ dữ kiện.', 'State your decision, reasoning, and supporting evidence.')}</p>
            </div>
            <button
              type="button"
              onClick={() => void saveProgress()}
              disabled={saving || !response.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-50"
            >
              <Save className="h-4 w-4" />
              {saving ? tr('Đang lưu', 'Saving') : tr('Lưu bài làm', 'Save response')}
            </button>
          </div>
          <textarea
            value={response}
            onChange={(event) => setResponse(event.target.value)}
            placeholder={tr('Phân tích vấn đề, lựa chọn phương án và giải thích vì sao...', 'Analyze the problem, choose an option, and explain why...')}
            className="mt-3 min-h-64 w-full resize-y rounded-lg border border-border bg-background p-3 text-sm leading-relaxed outline-none focus:border-primary/50"
          />
        </section>
      </div>
      <aside className="space-y-3">
        <section className="rounded-xl border border-border bg-card p-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold">{tr('Gợi ý theo tầng', 'Layered hints')}</h3>
            <button
              type="button"
              onClick={() => setShowHints((value) => !value)}
              className="rounded-lg border border-border px-2.5 py-1.5 text-xs font-semibold hover:bg-muted"
            >
              {showHints ? tr('Ẩn gợi ý', 'Hide hints') : tr('Mở gợi ý', 'Show hints')}
            </button>
          </div>
          {showHints
            ? <div className="mt-3 space-y-2">{renderSections(directHintSections)}</div>
            : <p className="mt-3 text-xs leading-relaxed text-muted-foreground">{tr('Chỉ mở khi bạn đã thử tự phân tích.', 'Open these only after attempting your own analysis.')}</p>}
        </section>
        <section className="rounded-xl border border-border bg-card p-4">
          <h3 className="text-sm font-semibold">{tr('Tự đánh giá theo rubric', 'Rubric self-assessment')}</h3>
          <div className="mt-3 space-y-2">
            {rubricSections.flatMap((section) => section.items?.length ? section.items : [section.body || section.title]).filter(Boolean).map((criterion, index) => {
              const key = `criterion-${index}`;
              const checked = Boolean(checkedCriteria[key]);
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setCheckedCriteria((current) => ({ ...current, [key]: !checked }))}
                  className={`flex w-full items-start gap-2 rounded-lg border px-3 py-2 text-left text-sm transition ${checked ? 'border-emerald-500/30 bg-emerald-500/10' : 'border-border hover:bg-muted'}`}
                >
                  <span className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border ${checked ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-muted-foreground/40'}`}>
                    {checked && <Check className="h-3 w-3" />}
                  </span>
                  <span>{criterion}</span>
                </button>
              );
            })}
          </div>
        </section>
      </aside>
    </div>
  );
}

function ExplanationPractice({ content, payload, initialProgress, onProgress }: Pick<Props, 'content' | 'payload' | 'initialProgress' | 'onProgress'>) {
  const tr = useArtifactTranslation();
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  const exercises = payload?.explanations?.length
    ? payload.explanations
    : sections.map((section) => ({
        question: section.title,
        hint: tr('Xác định khái niệm trung tâm và mối quan hệ được hỏi trước khi trả lời.', 'Identify the central concept and the relationship being asked about before answering.'),
        answer: section.body,
        explanation: (section.items || []).join('\n'),
        example: '',
      }));
  const [answers, setAnswers] = useState<Record<string, string>>(initialProgress?.answers || {});
  const [visibleHints, setVisibleHints] = useState<Record<string, boolean>>(initialProgress?.visible_hints || {});
  const [revealedAnswers, setRevealedAnswers] = useState<Record<string, boolean>>(initialProgress?.revealed_answers || {});
  const [saving, setSaving] = useState(false);
  const answeredCount = Object.values(answers).filter((answer) => answer.trim()).length;

  const saveProgress = async () => {
    setSaving(true);
    try {
      await onProgress?.({
        kind: 'faq',
        answers,
        visible_hints: visibleHints,
        revealed_answers: revealedAnswers,
        updated_at: new Date().toISOString(),
      });
    } catch {
      return;
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-primary/20 bg-primary/[0.04] p-4">
        <div>
          <h3 className="text-sm font-semibold">{tr('Luyện giải thích bằng lời của bạn', 'Explain it in your own words')}</h3>
          <p className="mt-0.5 text-xs text-muted-foreground">{tr('Đã trả lời', 'Answered')} {answeredCount}/{exercises.length} {tr('câu. Bạn có thể để trống và xem gợi ý trước.', 'questions. You may leave one blank and view a hint first.')}</p>
        </div>
        <button
          type="button"
          onClick={() => void saveProgress()}
          disabled={saving}
          className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-2 text-sm font-semibold hover:bg-muted disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          {saving ? tr('Đang lưu', 'Saving') : tr('Lưu tiến độ', 'Save progress')}
        </button>
      </section>
      {exercises.map((exercise, index) => {
        const key = `faq-${index}`;
        const showHint = Boolean(visibleHints[key]);
        const revealed = Boolean(revealedAnswers[key]);
        const deepExplanation = exercise.explanation || (exercise.details || []).join('\n');
        return (
          <section key={`${exercise.question}-${index}`} className="overflow-hidden rounded-xl border border-border bg-card">
            <div className="flex items-start gap-3 border-b border-border px-4 py-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-xs font-bold text-primary">{index + 1}</span>
              <h3 className="pt-1 text-sm font-semibold leading-relaxed">{exercise.question}</h3>
            </div>
            <div className="p-4">
              <textarea
                value={answers[key] || ''}
                onChange={(event) => setAnswers((current) => ({ ...current, [key]: event.target.value }))}
                placeholder={tr('Nhập câu trả lời của bạn (không bắt buộc)...', 'Enter your answer (optional)...')}
                className="h-24 w-full resize-y rounded-lg border border-border bg-background p-3 text-sm leading-relaxed outline-none focus:border-primary/50"
              />
              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setVisibleHints((current) => ({ ...current, [key]: !showHint }))}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-sm font-medium hover:bg-muted"
                >
                  <Lightbulb className="h-4 w-4 text-amber-500" />
                  {showHint ? tr('Ẩn gợi ý', 'Hide hint') : tr('Gợi ý nhỏ', 'Show hint')}
                </button>
                <button
                  type="button"
                  onClick={() => setRevealedAnswers((current) => ({ ...current, [key]: !revealed }))}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground"
                >
                  {revealed ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  {revealed ? tr('Ẩn đáp án', 'Hide answer') : tr('So đáp án', 'Compare answer')}
                </button>
              </div>
              {showHint && (
                <div className="mt-3 rounded-lg border border-amber-500/20 bg-amber-500/[0.07] p-3 text-sm leading-relaxed text-muted-foreground">
                  <span className="font-semibold text-amber-700 dark:text-amber-300">{tr('Gợi ý', 'Hint')}: </span>
                  {exercise.hint || tr('Hãy xác định khái niệm trung tâm, điều kiện áp dụng và mối quan hệ được hỏi.', 'Identify the central concept, applicable conditions, and the relationship being asked about.')}
                </div>
              )}
              {revealed && (
                <div className="mt-3 space-y-3 rounded-lg border border-emerald-500/20 bg-emerald-500/[0.05] p-4 text-sm leading-relaxed">
                  <div>
                    <p className="font-semibold text-emerald-700 dark:text-emerald-300">{tr('Đáp án tham khảo', 'Reference answer')}</p>
                    <p className="mt-1 whitespace-pre-line text-muted-foreground">{exercise.answer || tr('Chưa có đáp án.', 'No answer available.')}</p>
                  </div>
                  {deepExplanation && (
                    <div className="border-t border-border pt-3">
                      <p className="font-semibold">{tr('Giải thích sâu', 'Deep explanation')}</p>
                      <p className="mt-1 whitespace-pre-line text-muted-foreground">{deepExplanation}</p>
                    </div>
                  )}
                  {exercise.example && (
                    <div className="border-t border-border pt-3">
                      <p className="font-semibold">{tr('Ví dụ', 'Example')}</p>
                      <p className="mt-1 whitespace-pre-line text-muted-foreground">{exercise.example}</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}

function SectionCards({ content, payload, variant }: Pick<Props, 'content' | 'payload'> & { variant: 'faq' | 'annotated' | 'default' }) {
  const tr = useArtifactTranslation();
  const sections = payload?.sections?.length ? payload.sections : parseSections(content, tr('Nội dung', 'Content'));
  if (variant === 'faq') {
    const explanations = payload?.explanations?.length
      ? payload.explanations
      : sections.map((section) => ({ question: section.title, answer: section.body, details: section.items || [] }));
    return (
      <div className="space-y-2">
        {explanations.map((item, index) => (
            <details key={`${item.question}-${index}`} className="group overflow-hidden rounded-xl border border-border bg-card" open={index === 0}>
              <summary className="flex cursor-pointer list-none items-center gap-3 px-4 py-3 text-sm font-semibold transition hover:bg-muted/50">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-xs font-bold text-primary">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <span className="min-w-0 flex-1">{item.question}</span>
                <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
              </summary>
              <div className="border-t border-border bg-muted/20 px-4 py-3 text-sm leading-relaxed text-muted-foreground">
                {item.answer}
                {(item.details || []).map((detail, detailIndex) => <p key={detailIndex} className="mt-2">• {detail}</p>)}
              </div>
            </details>
        ))}
      </div>
    );
  }
  if (variant === 'annotated') {
    return (
      <div className="space-y-3">
        {sections.map((section, index) => (
          <section key={`${section.title}-${index}`} className="grid gap-3 rounded-xl border border-border bg-card p-4 md:grid-cols-[1fr_240px]">
            <div>
              <h3 className="text-sm font-semibold">{section.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{section.body}</p>
            </div>
            <aside className="rounded-lg border-l-4 border-l-amber-500 bg-amber-500/10 p-3">
              <p className="text-xs font-semibold uppercase text-amber-700 dark:text-amber-300">{tr('Chú thích', 'Annotation')}</p>
              {(section.items || []).slice(0, 4).map((item, itemIndex) => (
                <p key={itemIndex} className="mt-2 text-xs leading-relaxed text-muted-foreground">{item}</p>
              ))}
            </aside>
          </section>
        ))}
      </div>
    );
  }
  return markdown(content, 'rounded-xl border border-border bg-card p-5');
}

export function ArtifactSources({ chunks = [] }: { chunks?: StudySourceChunk[] }) {
  const tr = useArtifactTranslation();
  const sources = useMemo(() => {
    const seen = new Set<string>();
    return chunks.filter((chunk) => {
      const key = `${chunk.documentId}-${chunk.page ?? chunk.chunkIndex ?? chunk.chunkId}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    }).slice(0, 8);
  }, [chunks]);
  if (!sources.length) return null;
  return (
    <section className="mt-5 border-t border-border pt-4">
      <h3 className="text-sm font-semibold">{tr('Nguồn học liệu', 'Learning sources')}</h3>
      <div className="mt-2 grid gap-2 sm:grid-cols-2">
        {sources.map((source, index) => (
          <article key={`${source.chunkId}-${index}`} className="rounded-lg border border-border bg-card p-3">
            <p className="truncate text-sm font-semibold">{source.documentTitle}</p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              {source.page
                ? `${tr('Trang', 'Page')} ${source.page}`
                : `${tr('Đoạn', 'Chunk')} ${(source.chunkIndex ?? index) + 1}`}
            </p>
            <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-muted-foreground">{source.content}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

export function ArtifactViewer({ artifactId, artifactType, title, content, payload, outputLanguage, sourceChunks, showSources = true, initialProgress, onProgress }: Props) {
  const { language } = useI18n();
  let view;
  switch (artifactType) {
    case 'summary':
      view = <SummaryView content={content} />;
      break;
    case 'study_guide':
      view = <StudyGuideView content={content} payload={payload} />;
      break;
    case 'key_concepts':
      view = <KeyConceptsView content={content} />;
      break;
    case 'audio_script':
      view = <DialoguePodcast content={content} payload={payload} />;
      break;
    case 'mind_map':
      view = <MindMap title={title} content={content} payload={payload} />;
      break;
    case 'canvas_board':
      view = <CanvasBoard content={content} payload={payload} />;
      break;
    case 'compare_sources':
      view = <ComparisonMatrix content={content} payload={payload} />;
      break;
    case 'study_plan':
      view = <StudyPlan content={content} payload={payload} initialProgress={initialProgress} onProgress={onProgress} />;
      break;
    case 'exam_outline':
      view = <ExamOutlineView content={content} payload={payload} initialProgress={initialProgress} onProgress={onProgress} />;
      break;
    case 'five_min_lesson':
      view = <FiveMinuteLesson artifactId={artifactId} content={content} payload={payload} outputLanguage={outputLanguage} />;
      break;
    case 'mock_exam':
      view = <MockExam content={content} payload={payload} initialProgress={initialProgress} onProgress={onProgress} />;
      break;
    case 'case_study':
      view = <CaseStudyView content={content} payload={payload} initialProgress={initialProgress} onProgress={onProgress} />;
      break;
    case 'faq':
      view = <ExplanationPractice content={content} payload={payload} initialProgress={initialProgress} onProgress={onProgress} />;
      break;
    case 'annotated_reading':
      view = <AnnotatedReading content={content} payload={payload} />;
      break;
    default:
      view = <SectionCards content={content} payload={payload} variant="default" />;
  }

  return (
    <ArtifactLanguageContext.Provider value={language === 'en' ? 'en' : 'vi'}>
      {view}
      {showSources && <ArtifactSources chunks={sourceChunks} />}
    </ArtifactLanguageContext.Provider>
  );
}
