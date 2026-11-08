import { useEffect, useMemo, useRef, useState } from 'react';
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
import type { AppOutletContext } from '@/App';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS, queryClient, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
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
import { Dialog, DialogPortal, DialogOverlay, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { Content as DialogContent } from '@radix-ui/react-dialog';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

type TransformationId =
  | 'summary'
  | 'study_guide'
  | 'key_concepts'
  | 'faq'
  | 'quiz'
  | 'flashcards'
  | 'compare_sources'
  | 'mind_map'
  | 'audio_script'
  | 'mock_exam'
  | 'study_plan'
  | 'annotated_reading'
  | 'canvas_board'
  | 'case_study'
  | 'exam_outline'
  | 'five_min_lesson';

type TaskGroup = 'core' | 'practice' | 'visual' | 'planning';
type SummaryLevel = 'short' | 'standard' | 'detailed';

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

type TransformationConfig = {
  id: TransformationId;
  group: TaskGroup;
  icon: typeof Sparkles;
  title: string;
  shortTitle: string;
  desc: string;
  defaultPrompt: string;
  outputFormat: string;
  mode: 'rewrite' | 'expand' | 'summarize';
  requiresCount?: boolean;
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

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const readyStatuses = new Set(['READY', 'READY_BASIC', 'READY_ENRICHED']);

const summaryLevels: Array<{
  id: SummaryLevel;
  label: string;
  prompt: string;
}> = [
  {
    id: 'short',
    label: 'Ngắn',
    prompt: 'Tạo bản tóm tắt học liệu tối đa 250 từ và chỉ dùng thông tin trong nguồn. Trình bày đúng các heading Markdown: ## Mục tiêu, ## Ý chính (3-5 bullet), ## Thuật ngữ cần nhớ và ## Kết luận. Loại bỏ nội dung lặp, không suy diễn và ghi rõ nếu nguồn thiếu dữ kiện.',
  },
  {
    id: 'standard',
    label: 'Tiêu chuẩn',
    prompt: 'Tạo bản tóm tắt học thuật chỉ dựa trên nguồn. Trình bày đúng các heading Markdown: ## Mục tiêu học tập, ## Ý chính (5-7 bullet), ## Thuật ngữ cần nhớ, ## Ví dụ minh họa, ## Lỗi dễ nhầm và ## Tự kiểm tra (3 câu). Viết cô đọng, phân biệt dữ kiện với diễn giải và ghi rõ giới hạn khi nguồn chưa đủ.',
  },
  {
    id: 'detailed',
    label: 'Chi tiết',
    prompt: 'Tạo bản tóm tắt học thuật chi tiết và chỉ dựa trên nguồn. Trình bày đúng các heading Markdown: ## Bối cảnh và mục tiêu, ## Luận điểm chính (7-10 ý theo trình tự logic), ## Quan hệ nguyên nhân - kết quả, ## Thuật ngữ và định nghĩa, ## Ví dụ, ## Ngoại lệ hoặc giới hạn, ## Lỗi dễ nhầm và ## Tự kiểm tra (5 câu). Không lược bỏ dữ kiện quan trọng, không bịa và ghi rõ phần nguồn chưa giải đáp.',
  },
];

const summaryPrompt = (level: SummaryLevel) =>
  summaryLevels.find((item) => item.id === level)?.prompt || summaryLevels[1].prompt;

const transformations: TransformationConfig[] = [
  {
    id: 'summary',
    group: 'core',
    icon: FileText,
    title: 'Tóm tắt học liệu',
    shortTitle: 'Tóm tắt',
    desc: 'Rút gọn nội dung thành bản học nhanh có ý chính và ví dụ.',
    defaultPrompt: summaryPrompt('standard'),
    outputFormat: 'Markdown có tiêu đề, bullet và phần cần nhớ.',
    mode: 'summarize',
  },
  {
    id: 'study_guide',
    group: 'core',
    icon: BookOpen,
    title: 'Sổ tay học tập',
    shortTitle: 'Sổ tay',
    desc: 'Tổ chức kiến thức thành lộ trình học và checklist ôn tập.',
    defaultPrompt: 'Biên soạn sổ tay học tập có thể dùng để học theo từng bước và chỉ dựa trên nguồn. Trình bày đúng các heading Markdown: ## Mục tiêu học tập, ## Kiến thức nền cần có, ## Nội dung cốt lõi, ## Ví dụ có giải thích, ## Câu hỏi tự kiểm tra, ## Phần cần ôn lại và ## Checklist hoàn thành. Mỗi mục dùng bullet ngắn, có thứ tự ưu tiên và hành động học cụ thể; không biến thành bản tóm tắt lặp lại.',
    outputFormat: 'Sổ tay theo mục học và checklist tương tác.',
    mode: 'rewrite',
  },
  {
    id: 'key_concepts',
    group: 'core',
    icon: Brain,
    title: 'Trích xuất khái niệm',
    shortTitle: 'Khái niệm',
    desc: 'Lọc thuật ngữ, định nghĩa và mối liên hệ.',
    defaultPrompt: 'Trích xuất 8-15 khái niệm quan trọng nhất và chỉ dùng thông tin trong nguồn. Trả về một bảng Markdown duy nhất với đúng các cột: Khái niệm | Định nghĩa | Công thức/Quy tắc | Điều kiện áp dụng | Ví dụ | Liên hệ | Lỗi dễ nhầm. Nếu không có công thức hoặc quy tắc thì ghi “Không áp dụng”. Sắp xếp từ nền tảng đến nâng cao và không tạo thuật ngữ ngoài nguồn.',
    outputFormat: 'Bảng khái niệm, công thức và lỗi dễ nhầm.',
    mode: 'rewrite',
  },
  {
    id: 'faq',
    group: 'practice',
    icon: HelpCircle,
    title: 'Hỏi đáp luyện tập',
    shortTitle: 'Hỏi đáp',
    desc: 'Tự trả lời, mở gợi ý rồi đối chiếu lời giải có giải thích.',
    defaultPrompt: 'Tạo 6-8 câu hỏi tự luận ngắn chỉ dựa trên nguồn, ưu tiên “Vì sao?”, “Như thế nào?”, “Khi nào dùng?” và phân biệt khái niệm dễ nhầm. Mỗi câu phải theo đúng cấu trúc: heading ### Câu N: [câu hỏi], sau đó **Gợi ý:** một định hướng ngắn không lộ đáp án, **Đáp án:** câu trả lời chuẩn, **Giải thích sâu:** giải thích bản chất, **Ví dụ:** ví dụ áp dụng. Không lặp câu hỏi và không yêu cầu người học tự tìm lại chunk hay nguồn.',
    outputFormat: 'Bài hỏi đáp có ô trả lời, gợi ý và đáp án ẩn.',
    mode: 'rewrite',
  },
  {
    id: 'quiz',
    group: 'practice',
    icon: ListChecks,
    title: 'Quiz luyện tập',
    shortTitle: 'Quiz',
    desc: 'Tạo câu hỏi trắc nghiệm lưu vào DB và làm trực tiếp.',
    defaultPrompt: 'Tạo quiz trắc nghiệm bám sát nguồn, mỗi câu có 4 lựa chọn với phương án nhiễu hợp lý, đúng một đáp án, giải thích bản chất sau khi nộp bài và gắn kỹ năng Nhớ/Hiểu/Vận dụng/Phân tích. Phân bổ khoảng 30% dễ, 50% vừa và 20% khó; không dùng câu mẹo hoặc dữ kiện ngoài nguồn.',
    outputFormat: 'Quiz tương tác.',
    mode: 'rewrite',
    requiresCount: true,
  },
  {
    id: 'flashcards',
    group: 'practice',
    icon: Layers3,
    title: 'Flashcard ôn tập',
    shortTitle: 'Flashcard',
    desc: 'Tạo thẻ ghi nhớ lưu DB, có đánh dấu đã nhớ/cần ôn.',
    defaultPrompt: 'Tạo flashcard theo nguyên tắc active recall và lặp lại ngắt quãng: mặt trước chỉ chứa một câu hỏi rõ ràng; mặt sau trả lời cô đọng, có ví dụ khi cần và ghi nguồn ngắn. Mỗi thẻ kiểm tra đúng một đơn vị kiến thức, tránh câu hỏi quá rộng hoặc sao chép nguyên văn.',
    outputFormat: 'Flashcard tương tác.',
    mode: 'rewrite',
    requiresCount: true,
  },
  {
    id: 'mock_exam',
    group: 'practice',
    icon: GraduationCap,
    title: 'Đề thi giống đề thật',
    shortTitle: 'Đề thi',
    desc: 'Tạo đề ôn tập có cấu trúc, thang điểm và đáp án.',
    defaultPrompt: 'Thiết kế đề thi mô phỏng 45 phút, tổng 10 điểm và chỉ dựa trên nguồn. Bắt buộc chia ## Phần I - Trắc nghiệm và ## Phần II - Tự luận. Mỗi câu trắc nghiệm dùng heading ### Câu N [Trắc nghiệm] (x điểm), ghi câu hỏi rồi bốn lựa chọn trên bốn dòng riêng dạng - A. ..., - B. ..., - C. ..., - D. .... Mỗi câu tự luận dùng heading ### Câu N [Tự luận] (x điểm), ghi yêu cầu và dữ kiện rõ ràng. Cuối đề phải có ## Đáp án và hướng dẫn chấm, ghi đáp án từng câu trên dòng riêng. Không để lộ đáp án trong phần đề.',
    outputFormat: 'Đề thi + đáp án.',
    mode: 'rewrite',
  },
  {
    id: 'case_study',
    group: 'practice',
    icon: NotebookPen,
    title: 'Case study',
    shortTitle: 'Case',
    desc: 'Biến nội dung thành tình huống thực hành.',
    defaultPrompt: 'Tạo case study thực hành chỉ từ nguồn với đúng các phần: ## Bối cảnh, ## Dữ kiện, ## Nhiệm vụ, ## Câu hỏi phân tích, ## Gợi ý theo tầng và ## Tiêu chí đánh giá. Tình huống phải có quyết định hoặc vấn đề cần giải quyết. Mỗi gợi ý phải đưa ra hướng phân tích cụ thể hoặc bước suy luận tiếp theo, không được nói “xem chunk”, “đọc lại nguồn” hay chỉ dẫn chung chung; không tiết lộ lời giải hoàn chỉnh trước khi người học tự trả lời.',
    outputFormat: 'Case study hoàn chỉnh.',
    mode: 'expand',
  },
  {
    id: 'mind_map',
    group: 'visual',
    icon: MapIcon,
    title: 'Mind map',
    shortTitle: 'Mind map',
    desc: 'Phân cấp chủ đề thành nhánh chính và ý con dễ ghi nhớ.',
    defaultPrompt: 'Tạo mind map phân cấp và chỉ dựa trên nguồn. Đầu ra phải có đúng một heading # làm chủ đề trung tâm, 4-6 heading ## làm nhánh chính và dưới mỗi nhánh có 2-4 bullet làm ý con. Mỗi node tối đa 12 từ, dùng từ khóa thay vì câu văn dài, sắp xếp từ nền tảng đến ứng dụng và không chèn bảng, đoạn dẫn hay kết luận ngoài cây.',
    outputFormat: 'Cây kiến thức ba cấp có node và liên kết.',
    mode: 'rewrite',
  },
  {
    id: 'canvas_board',
    group: 'visual',
    icon: Workflow,
    title: 'Luồng kiến thức',
    shortTitle: 'Luồng kiến thức',
    desc: 'Xếp kiến thức thành các bước nối tiếp trên bảng trực quan.',
    defaultPrompt: 'Tạo bảng luồng kiến thức chỉ dựa trên nguồn. Dùng 4-6 heading ## theo đúng trình tự học hoặc trình tự quy trình; mỗi heading là một cột và có 2-5 bullet ngắn làm thẻ. Ưu tiên cấu trúc: Vấn đề → Kiến thức nền → Cơ chế hoặc quy trình → Ví dụ áp dụng → Lỗi dễ nhầm → Tự kiểm tra. Không dùng bảng Markdown, không lặp ý và không viết đoạn văn dài.',
    outputFormat: 'Bảng luồng nhiều cột có thứ tự và thẻ kiến thức.',
    mode: 'rewrite',
  },
  {
    id: 'compare_sources',
    group: 'visual',
    icon: GitCompare,
    title: 'So sánh nguồn',
    shortTitle: 'So sánh',
    desc: 'Đối chiếu ít nhất hai nguồn theo cùng một bộ tiêu chí.',
    defaultPrompt: 'So sánh từng nguồn đã chọn mà không gộp chúng thành một nội dung chung. Tạo heading ## Ma trận so sánh và ngay dưới là một bảng Markdown: cột đầu Tiêu chí, các cột còn lại dùng đúng tên từng nguồn. Bảng phải có các hàng Phạm vi, Mục tiêu, Khái niệm chính, Phương pháp hoặc lập luận, Ví dụ hoặc bằng chứng, Điểm mạnh, Hạn chế. Sau bảng tạo đúng ba heading ## Đồng thuận, ## Khác biệt hoặc mâu thuẫn, ## Kết luận học tập; mỗi phần dùng bullet và ghi rõ nguồn khi nhận định. Không bịa sự khác biệt nếu nguồn không nêu.',
    outputFormat: 'Ma trận theo nguồn + đồng thuận, mâu thuẫn và kết luận.',
    mode: 'rewrite',
  },
  {
    id: 'annotated_reading',
    group: 'visual',
    icon: PencilLine,
    title: 'Đọc và chú thích',
    shortTitle: 'Chú thích',
    desc: 'Đọc sâu các trích đoạn quan trọng với ghi chú bên lề.',
    defaultPrompt: 'Chọn 4-8 trích đoạn quan trọng nhất từ nguồn để đọc sâu, không biến kết quả thành bản tóm tắt hay sổ tay. Mỗi mục phải theo đúng mẫu: heading ## Đoạn N — [chủ đề ngắn]; dòng blockquote > chứa trích đoạn nguyên văn tối đa 60 từ; sau đó lần lượt ghi **Nhãn:** Cốt lõi/Ví dụ/Cảnh báo/Tranh luận, **Chú thích:** diễn giải đoạn khó, **Vì sao quan trọng:** vai trò trong bài học, **Câu hỏi bên lề:** một câu hỏi phản biện và **Liên hệ:** kiến thức hoặc ứng dụng liên quan. Không tạo thông tin ngoài nguồn.',
    outputFormat: 'Trích đoạn có highlight, chú thích và câu hỏi bên lề.',
    mode: 'rewrite',
  },
  {
    id: 'study_plan',
    group: 'planning',
    icon: CalendarDays,
    title: 'Kế hoạch học tự động',
    shortTitle: 'Kế hoạch',
    desc: 'Lập lịch học khả thi theo ngày, thời lượng và đầu ra.',
    defaultPrompt: 'Lập kế hoạch học trong 7 ngày, tổng thời lượng không quá 60 phút mỗi ngày. Phân bổ từ kiến thức nền đến vận dụng và ôn cách quãng. Mỗi ngày phải có một mục tiêu đo được và thời lượng rõ ràng. Dưới từng mục Nội dung, Thực hành, Tự kiểm tra và Sản phẩm, viết mỗi hoạt động trên một dòng checklist riêng theo mẫu - [ ] nội dung; không ghép nhiều ý trên cùng dòng. Nếu cần kèm lời giải cho câu tự kiểm tra, đặt sau dòng **Đáp án đối chiếu từ nguồn:** rồi dùng bullet thường; không thêm checkbox cho tiêu đề hoặc đáp án. Ngày cuối có bài kiểm tra tổng hợp và bước điều chỉnh kế hoạch theo kết quả.',
    outputFormat: 'Lịch học theo ngày có checklist và tiến độ.',
    mode: 'rewrite',
  },
  {
    id: 'audio_script',
    group: 'planning',
    icon: AudioLines,
    title: 'Podcast đối thoại',
    shortTitle: 'Podcast',
    desc: 'Hai người đối thoại để giảng lại và phản biện tài liệu.',
    defaultPrompt: 'Tạo podcast học tập 5-7 phút giữa hai người: Giảng viên giải thích rõ ràng, Người học đặt câu hỏi thật, nêu chỗ dễ nhầm và thử diễn giải lại. Chia thành 4-6 phân đoạn từ khởi động, kiến thức cốt lõi, ví dụ, phản biện đến tổng kết. Mỗi lượt thoại ngắn 1-3 câu, tự nhiên, không tâng bốc, không đọc nguyên văn tài liệu và kết thúc bằng ba câu hỏi tự kiểm tra.',
    outputFormat: 'Podcast hai vai có phân đoạn và transcript.',
    mode: 'expand',
  },
  {
    id: 'exam_outline',
    group: 'planning',
    icon: ClipboardList,
    title: 'Đề cương thi',
    shortTitle: 'Đề cương',
    desc: 'Xác định phạm vi, trọng số và mức làm chủ trước kỳ thi.',
    defaultPrompt: 'Tạo đề cương ôn thi chỉ dựa trên nguồn. Chia 5-10 chủ đề, gán mức ưu tiên Cao/Trung bình/Thấp và trọng số phần trăm có tổng bằng 100%. Với mỗi chủ đề, trình bày Kiến thức cần làm chủ, Dạng câu hỏi, Lỗi thường gặp và Cách ôn; mỗi ý phải nằm trên một dòng bullet riêng và không lặp lại tên mục trong từng bullet. Mục Tự xác nhận dùng từng dòng checklist - [ ] với tiêu chí đo được. Không sinh đề thi hoặc đáp án thay cho đề cương.',
    outputFormat: 'Ma trận trọng tâm ôn thi có checklist làm chủ.',
    mode: 'rewrite',
  },
  {
    id: 'five_min_lesson',
    group: 'planning',
    icon: GraduationCap,
    title: 'Video bài giảng 5 phút',
    shortTitle: 'Video 5 phút',
    desc: 'Tạo video có người dẫn, minh họa, phụ đề và điều khiển phát.',
    defaultPrompt: 'Thiết kế kịch bản video bài giảng khoảng 5 phút dựa trên học liệu, gồm 6-8 cảnh và tổng thời lượng 270-330 giây. Mỗi cảnh có tiêu đề, thời lượng 30-55 giây, một thông điệp chính, 2-4 ý minh họa ngắn, lời dẫn tự nhiên đủ để nói hết thời lượng và mô tả hình cụ thể. Sắp xếp lời dẫn theo các nhịp giải thích rõ ràng để hệ thống dựng 15-20 ảnh AI khác nhau cho toàn video, mỗi ảnh bám đúng đoạn lời nói tương ứng; không dùng hình lặp hoặc nội dung không có trong nguồn. Luồng bài giảng gồm vấn đề, kiến thức nền, cơ chế, ví dụ, lỗi dễ nhầm, tổng kết và một câu tự kiểm tra. Không gọi kết quả là slide hoặc kéo dài video bằng khoảng lặng.',
    outputFormat: 'Video bài giảng có người dẫn, cảnh minh họa, phụ đề và timeline.',
    mode: 'expand',
  },
];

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

export default function Transformations() {
  const [searchParams, setSearchParams] = useSearchParams();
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

  const [workspaceId, setWorkspaceId] = useState(() => localStorage.getItem('currentWorkspaceId') || 'default');
  const initialUiStateRef = useRef(
    useTransformationsStore.getState().workspaceState[workspaceId]
  );
  const initialUiState = initialUiStateRef.current;
  const saveWorkspaceState = useTransformationsStore((state) => state.saveWorkspaceState);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [models, setModels] = useState<AIModel[]>([]);
  const [selectedModel, setSelectedModel] = useState(initialUiState?.selectedModel || 'auto');
  const [outputLanguageOverride, setOutputLanguageOverride] = useState<'vi' | 'en' | null>(initialUiState?.outputLanguage || null);
  const outputLanguage = outputLanguageOverride || language;
  const [configPopoverOpen, setConfigPopoverOpen] = useState(false);
  const [modelPopoverOpen, setModelPopoverOpen] = useState(false);
  const [taskPopoverOpen, setTaskPopoverOpen] = useState<string | null>(null);
  const [selectedDocumentIds, setSelectedDocumentIds] = useState<string[]>(initialUiState?.selectedDocumentIds || []);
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
  const [loadingDocs, setLoadingDocs] = useState(false);
  const creatingRunWorkspacesRef = useRef(new Set<string>());
  const [creatingRunWorkspaces, setCreatingRunWorkspaces] = useState<Set<string>>(new Set());
  const [savingNotebookId, setSavingNotebookId] = useState<string | null>(null);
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
  const selectedOutput = outputs.find((item) => item.id === selectedOutputId) || outputs[0];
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
    const handleWorkspaceChange = (event: Event) => {
      const nextWorkspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId')
        || 'default';
      const restored = useTransformationsStore.getState().workspaceState[nextWorkspaceId];
      activeWorkspaceId.current = nextWorkspaceId;
      setDocuments([]);
      setCategories([]);
      setOutputs([]);
      setLoadingDocs(true);
      setStudyModalOpen(false);
      setPendingDelete(null);
      setDeletePopoverId(null);
      setWorkspaceId(nextWorkspaceId);
      setSelectedModel(restored?.selectedModel || 'auto');
      setOutputLanguageOverride(restored?.outputLanguage || null);
      setSelectedDocumentIds(restored?.selectedDocumentIds || []);
      setSelectedCategoryId(restored?.selectedCategoryId || null);
      setSourceSearch(restored?.sourceSearch || '');
      setManualText(restored?.manualText || '');
      const restoredAction = artifactTypeToTransformation(restored?.activeAction || 'summary');
      setActiveAction(restoredAction);
      setSummaryLevel((restored?.summaryLevel as SummaryLevel) || 'standard');
      setInstruction(
        restored?.instruction
        || configById.get(restoredAction)?.defaultPrompt
        || baseConfigById.get(restoredAction)?.defaultPrompt
        || ''
      );
      setCount(restored?.count || 8);
      setMockExamChoiceCount(restored?.mockExamChoiceCount || 8);
      setMockExamEssayCount(restored?.mockExamEssayCount || 2);
      setSelectedOutputId(restored?.selectedOutputId || null);
    };
    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChange as EventListener);
    return () => window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChange as EventListener);
  }, [configById]);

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
      setSelectedModel((currentModel) =>
        currentModel === 'auto' ? currentModel : getSelectedModel(currentModel, textModels)?.id ?? 'auto'
      );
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
    setSearchParams({ tab: id });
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
    if (downloadingOutputId || item.status === 'pending') return;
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

  const renderStudyHeaderActions = (item: OutputItem) => (
    <div className="flex shrink-0 gap-1">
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
        disabled={downloadingOutputId === item.id || item.status === 'pending'}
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

  return (
    <div className="flex min-h-0 flex-col lg:h-[calc(100vh-5rem)] lg:overflow-hidden">
      <div className="mb-2 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold tracking-tight">{tx.title}</h1>
          <p className="text-xs text-muted-foreground">{tx.subtitle}</p>
        </div>
        <button
          type="button"
          onClick={runTransformation}
          disabled={creatingRun}
          className="inline-flex min-w-[132px] items-center justify-center gap-2 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {creatingRun ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          {`${tx.create} ${current.shortTitle}`}
          {runningJobCount > 0 && (
            <span className="rounded-full bg-primary-foreground/20 px-1.5 py-0.5 text-xs tabular-nums">
              {runningJobCount}
            </span>
          )}
        </button>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-12 items-start gap-2 lg:items-stretch lg:overflow-hidden">
        <aside className="col-span-12 flex min-h-0 flex-col overflow-hidden rounded-xl border border-border bg-card lg:col-span-3">
          <div className="border-b border-border p-2.5">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold">{tx.sourceLibrary}</h2>
                <p className="text-xs text-muted-foreground">{selectedDocumentIds.length} {tx.selectedSources}</p>
              </div>
              <div className="flex items-center gap-1">
                <Popover>
                  <PopoverTrigger asChild>
                    <button
                      type="button"
                      className={`relative rounded-lg border p-1.5 transition ${selectedCategoryId
                        ? 'border-primary/50 bg-primary/10 text-primary'
                        : 'border-border text-muted-foreground hover:bg-muted hover:text-foreground'
                      }`}
                      title={tx.filterByCategory}
                      aria-label={tx.filterByCategory}
                      aria-pressed={Boolean(selectedCategoryId)}
                    >
                      <ListFilter className="h-4 w-4" />
                      {selectedCategoryId && (
                        <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full border border-card bg-primary" />
                      )}
                    </button>
                  </PopoverTrigger>
                  <PopoverContent align="end" className="w-64 p-2">
                    <p className="px-2 pb-1.5 text-xs font-medium text-muted-foreground">
                      {tx.filterByCategory}
                    </p>
                    <div className="max-h-56 space-y-1 overflow-y-auto">
                      <button
                        type="button"
                        onClick={() => setSelectedCategoryId(null)}
                        className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm ${!selectedCategoryId ? 'bg-primary/10 text-primary' : 'hover:bg-muted'}`}
                      >
                        <span className="min-w-0 flex-1 truncate">{tx.allCategories}</span>
                        <span className="text-xs tabular-nums text-muted-foreground">{documents.length}</span>
                        {!selectedCategoryId && <Check className="h-4 w-4 shrink-0" />}
                      </button>
                      {categories.map((category) => {
                        const selected = selectedCategoryId === category.id;
                        return (
                          <button
                            key={category.id}
                            type="button"
                            onClick={() => setSelectedCategoryId(category.id)}
                            className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm ${selected ? 'bg-primary/10 text-primary' : 'hover:bg-muted'}`}
                          >
                            <span
                              className="h-2.5 w-2.5 shrink-0 rounded-sm"
                              style={{ backgroundColor: category.color || '#3b82f6' }}
                            />
                            <span className="min-w-0 flex-1 truncate">{category.name}</span>
                            <span className="text-xs tabular-nums text-muted-foreground">{category.documentCount}</span>
                            {selected && <Check className="h-4 w-4 shrink-0" />}
                          </button>
                        );
                      })}
                      <button
                        type="button"
                        onClick={() => setSelectedCategoryId('uncategorized')}
                        className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm ${selectedCategoryId === 'uncategorized' ? 'bg-primary/10 text-primary' : 'hover:bg-muted'}`}
                      >
                        <span className="h-2.5 w-2.5 shrink-0 rounded-sm border border-border bg-muted" />
                        <span className="min-w-0 flex-1 truncate">{tx.uncategorized}</span>
                        <span className="text-xs tabular-nums text-muted-foreground">{uncategorizedDocumentCount}</span>
                        {selectedCategoryId === 'uncategorized' && <Check className="h-4 w-4 shrink-0" />}
                      </button>
                    </div>
                  </PopoverContent>
                </Popover>
                <Link
                  to="/knowledge"
                  className="rounded-lg border border-border p-1.5 text-muted-foreground transition hover:bg-muted hover:text-foreground"
                  title={tx.openLibrary}
                  aria-label={tx.openLibrary}
                >
                  <ArrowUpRight className="h-4 w-4" />
                </Link>
                <button
                  type="button"
                  onClick={allVisibleDocumentsSelected ? clearSelectedDocuments : selectAllDocuments}
                  disabled={selectableDocumentIds.length === 0}
                  className={`rounded-lg border p-1.5 transition disabled:cursor-not-allowed disabled:opacity-45 ${
                    allVisibleDocumentsSelected
                      ? 'border-primary/50 bg-primary/10 text-primary'
                      : 'border-border text-muted-foreground hover:bg-muted hover:text-foreground'
                  }`}
                  title={allVisibleDocumentsSelected ? tx.clearSelection : tx.selectAll}
                  aria-label={allVisibleDocumentsSelected ? tx.clearSelection : tx.selectAll}
                  aria-pressed={allVisibleDocumentsSelected}
                >
                  <Check className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => void loadInitialData(workspaceId, true)}
                  disabled={loadingDocs}
                  className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-muted disabled:cursor-not-allowed disabled:opacity-50"
                  title={tx.refresh}
                  aria-label={tx.refresh}
                >
                  <RefreshCw className={`h-4 w-4 ${loadingDocs ? 'animate-spin' : ''}`} />
                </button>
              </div>
            </div>
            <div className="mt-2 flex min-w-0 items-center">
              <div className="flex min-w-0 flex-1 items-center gap-2 rounded-lg border border-border bg-background px-2.5 py-1.5">
                <Search className="h-4 w-4 shrink-0 text-muted-foreground" />
                <input
                  value={sourceSearch}
                  onChange={(event) => setSourceSearch(event.target.value)}
                  placeholder={tx.searchSources}
                  className="min-w-0 flex-1 bg-transparent text-sm outline-none placeholder:text-muted-foreground"
                />
              </div>
            </div>
          </div>

          <div className="scrollbar-thin max-h-72 min-h-0 flex-1 space-y-1.5 overflow-y-auto p-2.5 lg:max-h-none">
            {filteredDocuments.map((doc) => {
              const selected = selectedDocumentIds.includes(doc.id);
              const usable = isReadyDocument(doc);
              return (
                <button
                  key={doc.id}
                  type="button"
                  onClick={() => toggleDocument(doc)}
                  className={`w-full rounded-lg border p-2.5 text-left transition ${selected
                      ? 'border-primary/60 bg-primary/10 text-primary'
                      : 'border-border bg-background hover:border-primary/30 hover:bg-muted/60'
                    } ${!usable ? 'opacity-60' : ''}`}
                >
                  <div className="flex items-start gap-2">
                    <FileText className="mt-0.5 h-4 w-4 flex-shrink-0" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">{documentTitle(doc)}</p>
                      <p className="mt-0.5 truncate text-xs text-muted-foreground">
                        {doc.chunkCount || 0} {tx.chunkUnit} · {formatDate(doc.updatedAt || doc.createdAt)}
                      </p>
                      <span className={`mt-2 inline-flex rounded-full px-2 py-0.5 text-[11px] font-semibold ${usable ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-300' : 'bg-amber-500/10 text-amber-600 dark:text-amber-300'
                        }`}>
                        {normalizeStatus(doc.status) || tx.unknownStatus}
                      </span>
                    </div>
                    {selected && <CheckCircle2 className="h-4 w-4 flex-shrink-0" />}
                  </div>
                </button>
              );
            })}
            {filteredDocuments.length === 0 && (
              <div className="rounded-lg border border-dashed border-border p-3 text-center text-xs text-muted-foreground">
                {tx.noSources}
              </div>
            )}
          </div>
          <div className="border-t border-border p-2.5">
            <label className="text-sm font-semibold">{tx.manualContent}</label>
            <p className="mt-0.5 text-xs text-muted-foreground">{tx.manualContentHint}</p>
            <textarea
              value={manualText}
              onChange={(event) => setManualText(event.target.value)}
              placeholder={tx.manualContentPlaceholder}
              className="mt-1.5 h-28 w-full resize-none rounded-lg border border-border bg-background px-2.5 py-2 text-sm leading-relaxed outline-none focus:border-primary/50"
            />
          </div>
        </aside>

        <section className="col-span-12 flex min-h-0 flex-col gap-2 lg:col-span-6 lg:overflow-hidden">
          <div className="flex min-h-0 flex-col rounded-xl border border-border bg-card p-2.5 lg:basis-[60%] lg:overflow-hidden">
            <div className="mb-2">
              <h2 className="text-sm font-semibold">{tx.learningTasks}</h2>
              <p className="text-xs text-muted-foreground">{tx.learningTasksHint}</p>
            </div>
            <div data-testid="study-task-grid" className="grid min-h-0 flex-1 auto-rows-[minmax(84px,1fr)] grid-cols-2 gap-1.5 sm:grid-cols-3 lg:overflow-y-auto">
              {localizedFamilies.map((family) => {
                const Icon = family.icon;
                const selected = family.actions.includes(activeAction);
                const cardContent = (
                  <div className="flex h-full items-center gap-2">
                    <div className={`shrink-0 rounded-lg p-2 ${selected ? 'bg-primary text-primary-foreground' : 'bg-muted text-primary'}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="flex min-w-0 flex-1 flex-col justify-center">
                      <p className="truncate text-sm font-semibold">{family.shortTitle}</p>
                      <p className="mt-1 line-clamp-2 text-xs leading-4 text-muted-foreground">{family.desc}</p>
                    </div>
                    {family.actions.length > 1 && <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" />}
                  </div>
                );
                const cardClassName = `h-full min-h-[72px] w-full rounded-lg border p-2.5 text-left transition ${selected
                  ? 'border-primary/60 bg-primary/10 shadow-sm shadow-primary/10'
                  : 'border-border bg-background hover:border-primary/30 hover:bg-muted/60'
                }`;

                if (family.actions.length === 1) {
                  return (
                  <button
                    key={family.id}
                    type="button"
                    data-testid="study-task-card"
                    onClick={() => selectTask(family.actions[0])}
                    title={`${family.title}: ${family.desc}`}
                    className={cardClassName}
                  >
                    {cardContent}
                  </button>
                  );
                }

                return (
                  <Popover
                    key={family.id}
                    open={taskPopoverOpen === family.id}
                    onOpenChange={(open) => setTaskPopoverOpen(open ? family.id : null)}
                  >
                    <PopoverTrigger asChild>
                      <button type="button" data-testid="study-task-card" title={`${family.title}: ${family.desc}`} className={cardClassName}>
                        {cardContent}
                      </button>
                    </PopoverTrigger>
                    <PopoverContent className="w-72 p-1.5" align="start">
                      <div className="space-y-1">
                        {family.actions.map((action) => {
                          const actionConfig = configById.get(action);
                          const actionSelected = activeAction === action;
                          if (!actionConfig) return null;
                          const ActionIcon = actionConfig.icon;
                          return (
                            <button
                              key={action}
                              type="button"
                              onClick={() => {
                                selectTask(action);
                                setTaskPopoverOpen(null);
                              }}
                              className={`flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left transition ${
                                actionSelected ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                              }`}
                            >
                              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                                actionSelected ? 'bg-primary text-primary-foreground' : 'bg-muted text-primary'
                              }`}>
                                <ActionIcon className="h-4 w-4" />
                              </span>
                              <span className="min-w-0 flex-1">
                                <span className="block text-sm font-semibold">{actionConfig.shortTitle}</span>
                                <span className="mt-0.5 block text-xs leading-4 text-muted-foreground">{actionConfig.desc}</span>
                              </span>
                              {actionSelected && <Check className="ml-auto h-4 w-4 shrink-0" />}
                            </button>
                          );
                        })}
                      </div>
                    </PopoverContent>
                  </Popover>
                );
              })}
            </div>
          </div>

          <div className="flex min-h-0 flex-col rounded-xl border border-border bg-card p-2.5 lg:basis-[40%]">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <label className="text-sm font-semibold">{tx.aiInstruction}</label>
              <div className="flex items-center justify-end gap-1.5">
                <Popover open={configPopoverOpen} onOpenChange={(open) => {
                  setConfigPopoverOpen(open);
                  if (!open) setModelPopoverOpen(false);
                }}>
                  <PopoverTrigger asChild>
                    <button
                      type="button"
                      className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground"
                      title={tx.aiOptions}
                      aria-label={tx.aiOptions}
                      aria-expanded={configPopoverOpen}
                    >
                      <Settings2 className="h-4 w-4" />
                    </button>
                  </PopoverTrigger>
                  <PopoverContent className="max-h-[min(70vh,520px)] w-72 max-w-[calc(100vw-2rem)] space-y-4 overflow-y-auto p-3" align="end">
                    <div className="space-y-1.5">
                      <div className="text-xs font-semibold text-muted-foreground">{tx.outputLanguage}</div>
                      <div className="inline-flex items-center rounded-lg border border-border bg-background p-0.5" role="group" aria-label={tx.outputLanguage}>
                  {(['vi', 'en'] as const).map((option) => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => setOutputLanguageOverride(option)}
                      className={`rounded-md px-2.5 py-1 text-sm font-medium transition ${outputLanguage === option ? 'bg-primary text-primary-foreground shadow-sm' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}
                      aria-label={`${tx.outputLanguage}: ${option === 'vi' ? 'Tiếng Việt' : 'English'}`}
                      aria-pressed={outputLanguage === option}
                    >
                      {option === 'vi' ? 'Vi' : 'En'}
                    </button>
                  ))}
                      </div>
                    </div>
                {activeAction === 'summary' && (
                  <div className="space-y-1.5">
                    <div className="text-xs font-semibold text-muted-foreground">{tx.summaryLevel}</div>
                  <div
                    className="inline-flex items-center rounded-lg border border-border bg-background p-0.5"
                    role="group"
                    aria-label={tx.summaryLevel}
                  >
                    {localizedSummaryLevels.map((level) => (
                      <button
                        key={level.id}
                        type="button"
                        onClick={() => {
                          setSummaryLevel(level.id);
                          setInstruction(level.prompt);
                        }}
                        className={`rounded-md px-2.5 py-1 text-sm font-medium transition ${
                          summaryLevel === level.id
                            ? 'bg-primary text-primary-foreground shadow-sm'
                            : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                        }`}
                        aria-pressed={summaryLevel === level.id}
                      >
                        {level.label}
                      </button>
                    ))}
                  </div>
                  </div>
                )}
                {current.requiresCount && (
                  <div className="space-y-1.5">
                    <div className="text-xs font-semibold text-muted-foreground">{tx.quantity}</div>
                  <label className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-2.5 py-1.5 text-sm font-medium">
                    <input
                      type="number"
                      min={3}
                      max={activeAction === 'flashcards' ? 30 : 20}
                      value={count}
                      onChange={(event) => {
                        const maximum = activeAction === 'flashcards' ? 30 : 20;
                        setCount(Math.max(3, Math.min(maximum, Number(event.target.value) || 3)));
                      }}
                      className="w-12 bg-transparent text-center text-sm outline-none"
                      aria-label={tx.quantity}
                    />
                  </label>
                  </div>
                )}
                {activeAction === 'mock_exam' && (
                  <div className="space-y-1.5">
                    <div className="text-xs font-semibold text-muted-foreground">{tx.quantity}</div>
                  <div className="grid gap-1 rounded-lg border border-border bg-background p-1">
                    <label className="flex items-center justify-between gap-3 rounded-md px-2 py-1 text-sm font-medium">
                      <span>{tx.multipleChoice}</span>
                      <input
                        type="number"
                        min={1}
                        max={30}
                        value={mockExamChoiceCount}
                        onChange={(event) => setMockExamChoiceCount(Math.max(1, Math.min(30, Number(event.target.value) || 1)))}
                        className="w-10 bg-transparent text-center text-sm outline-none"
                        aria-label={`${tx.multipleChoice}: ${tx.quantity}`}
                      />
                    </label>
                    <label className="flex items-center justify-between gap-3 rounded-md px-2 py-1 text-sm font-medium">
                      <span>{tx.essay}</span>
                      <input
                        type="number"
                        min={1}
                        max={10}
                        value={mockExamEssayCount}
                        onChange={(event) => setMockExamEssayCount(Math.max(1, Math.min(10, Number(event.target.value) || 1)))}
                        className="w-10 bg-transparent text-center text-sm outline-none"
                        aria-label={`${tx.essay}: ${tx.quantity}`}
                      />
                    </label>
                  </div>
                  </div>
                )}
                    <div className="space-y-1.5">
                      <div className="text-xs font-semibold text-muted-foreground">{tx.chooseModel}</div>
                      <button
                        type="button"
                        className="flex w-44 shrink-0 items-center justify-between gap-2 rounded-lg border border-border bg-background px-2.5 py-1.5 text-sm font-medium transition hover:bg-muted"
                        title={tx.modelForResult}
                        aria-label={tx.chooseModel}
                        aria-expanded={modelPopoverOpen}
                        onClick={() => setModelPopoverOpen((open) => !open)}
                      >
                        <span className="min-w-0 truncate">{selectedModelLabel}</span>
                        <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" />
                      </button>
                      {modelPopoverOpen && (
                        <div className="max-h-56 overflow-y-auto rounded-lg border border-border bg-background p-1">
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedModel('auto');
                              setModelPopoverOpen(false);
                            }}
                            className={`flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-2 text-left text-sm transition ${
                              selectedModel === 'auto' ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                            }`}
                          >
                            <span className="truncate font-medium">{tx.autoModel}</span>
                            {selectedModel === 'auto' && <Check className="h-4 w-4 shrink-0" />}
                          </button>
                          <div className="my-1.5 border-t border-border" />
                          {Object.entries(groupedModels).map(([provider, providerModels]) => (
                            <div key={provider} className="mb-1.5 last:mb-0">
                              <div className="px-2.5 py-1 text-xs font-semibold uppercase text-muted-foreground">
                                {provider}
                              </div>
                              {providerModels.map((model) => {
                                const selected = selectedModel === model.id;
                                return (
                                  <button
                                    key={model.id}
                                    type="button"
                                    disabled={!model.available}
                                    onClick={() => {
                                      setSelectedModel(model.id);
                                      setModelPopoverOpen(false);
                                    }}
                                    className={`flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-2 text-left text-sm transition ${
                                      selected
                                        ? 'bg-primary/10 text-primary'
                                        : model.available
                                          ? 'hover:bg-muted'
                                          : 'cursor-not-allowed opacity-45'
                                    }`}
                                  >
                                    <span className="min-w-0">
                                      <span className="block truncate font-medium">{getModelDisplayName(model)}</span>
                                      <span className="block whitespace-normal break-all text-xs font-normal text-muted-foreground">{model.upstreamId}</span>
                                      {!model.available && (
                                        <span className="block text-xs font-normal text-muted-foreground">
                                          {tx.practice.unavailable}
                                        </span>
                                      )}
                                    </span>
                                    <span className="flex shrink-0 items-center gap-1.5">
                                      {model.quota !== undefined && (
                                        <span className="text-xs text-muted-foreground">{model.quota}%</span>
                                      )}
                                      {selected && <Check className="h-4 w-4" />}
                                    </span>
                                  </button>
                                );
                              })}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </PopoverContent>
                </Popover>
                    <TooltipProvider delayDuration={250}>
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <button
                            type="button"
                            onClick={() => setInstruction(currentPromptTemplate)}
                            aria-label={tx.practice.templatePrompt}
                            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground"
                          >
                            <Sparkles className="h-4 w-4" />
                          </button>
                        </TooltipTrigger>
                        <TooltipContent side="top">{tx.practice.templatePrompt}</TooltipContent>
                      </Tooltip>
                    </TooltipProvider>
              </div>
            </div>
            <textarea
              value={instruction}
              onChange={(event) => setInstruction(event.target.value)}
              placeholder={tx.practice.instructionPlaceholder}
              className="h-48 min-h-28 flex-1 resize-none overflow-y-auto rounded-lg border border-border bg-background px-3 py-2.5 text-sm leading-relaxed outline-none focus:border-primary/50 lg:h-auto"
            />
          </div>

        </section>

        <aside className="col-span-12 flex min-h-0 flex-col overflow-hidden rounded-xl border border-border bg-card lg:col-span-3">
          <div className="border-b border-border p-2.5">
            {resultSelectionMode ? (
              <div className="flex min-h-8 w-full items-center gap-1">
                  <span className="min-w-0 flex-1 truncate text-xs font-semibold text-muted-foreground">
                    {selectedResultIds.size} {t.common.selectedItems}
                  </span>
                  <button
                    type="button"
                    onClick={toggleAllResults}
                    disabled={deletableOutputs.length === 0 || bulkDeletingResults}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
                    title={selectedResultIds.size === deletableOutputs.length ? t.common.deselectAll : t.common.selectAll}
                    aria-label={selectedResultIds.size === deletableOutputs.length ? t.common.deselectAll : t.common.selectAll}
                  >
                    <ListChecks className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setBulkResultDeleteOpen(true)}
                    disabled={selectedResultIds.size === 0 || bulkDeletingResults}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-destructive/30 text-destructive transition hover:bg-destructive/10 disabled:opacity-40"
                    title={t.common.deleteSelected}
                    aria-label={t.common.deleteSelected}
                  >
                    {bulkDeletingResults ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setResultSelectionMode(false);
                      setSelectedResultIds(new Set());
                    }}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground"
                    title={t.common.cancelSelection}
                    aria-label={t.common.cancelSelection}
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
              </div>
            ) : (
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <h2 className="truncate text-sm font-semibold">{tx.learningResults}</h2>
                  <p className="truncate text-xs text-muted-foreground">
                    {outputs.filter((item) => item.status !== 'pending' && item.status !== 'failed').length} {tx.dynamic.resultUnit}
                    {runningJobCount > 0 ? ` · ${runningJobCount} ${tx.dynamic.running}` : ''}
                  </p>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <span className="rounded-full bg-primary/10 px-2 py-1 text-xs font-semibold text-primary">
                    {tx.learnNow}
                  </span>
                  <button
                    type="button"
                    onClick={() => setResultSelectionMode(true)}
                    disabled={deletableOutputs.length === 0}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
                    title={t.common.selectItems}
                    aria-label={t.common.selectItems}
                  >
                    <ListChecks className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="scrollbar-thin max-h-96 min-h-0 flex-1 space-y-1.5 overflow-y-auto p-2.5 lg:max-h-none">
            {outputs.map((item) => {
              const config = configById.get(item.type);
              const Icon = config?.icon || FileText;
              const pending = item.status === 'pending';
              const failed = item.status === 'failed';
              const selected = !pending && !failed && selectedOutputId === item.id;
              const canDelete = !pending && Boolean(resultDeleteRef(item));
              const quality = item.meta?.quality as { status?: string; score?: number } | undefined;
              return (
                <div
                  key={item.id}
                  className={`group relative w-full rounded-lg border p-2.5 text-left transition ${
                    pending
                      ? 'cursor-wait border-primary/30 bg-primary/[0.04]'
                      : failed
                        ? 'border-red-500/30 bg-red-500/[0.04] hover:bg-red-500/[0.08]'
                        : selected
                          ? 'border-primary/60 bg-primary/10'
                          : 'border-border bg-background hover:border-primary/30 hover:bg-muted/60'
                  } ${selectedResultIds.has(item.id) ? 'ring-1 ring-primary/60' : ''}`}
                >
                  {resultSelectionMode && canDelete && (
                    <input
                      type="checkbox"
                      checked={selectedResultIds.has(item.id)}
                      onChange={() => toggleResultSelection(item.id)}
                      className="absolute left-2.5 top-3.5 z-10 h-4 w-4 accent-primary"
                      aria-label={`${t.common.selected}: ${item.title}`}
                    />
                  )}
                  <button
                    type="button"
                    disabled={pending}
                    onClick={() => {
                      if (failed) {
                        pushToast({ type: 'error', message: item.error || tx.messages.generationFailed });
                        return;
                      }
                      openOutputForStudy(item.id);
                    }}
                    className={`w-full pr-14 text-left ${resultSelectionMode && canDelete ? 'pl-6' : ''}`}
                  >
                  <div className="flex items-start gap-2">
                    <div className="rounded-lg bg-primary/10 p-1.5 text-primary">
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <p className="min-w-0 flex-1 truncate text-sm font-semibold">{item.title}</p>
                        {pending && <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-primary" />}
                        {failed && <span className="h-2 w-2 shrink-0 rounded-full bg-red-500" />}
                      </div>
                      <p className="mt-0.5 line-clamp-2 text-xs leading-snug text-muted-foreground">{cleanMarkdown(item.content)}</p>
                      <p className={`mt-2 text-xs ${failed ? 'text-red-500' : pending ? 'text-primary' : 'text-muted-foreground'}`}>
                        {pending
                          ? `${item.stage || 'queued'} · ${item.progress || 0}%`
                          : failed
                            ? `${tx.stages.failed} · ${tx.retry}`
                            : `${formatDate(item.createdAt)} · ${config?.shortTitle}`}
                      </p>
                      {!pending && !failed && quality?.status && (
                        <span className={`mt-1.5 inline-flex rounded-full px-1.5 py-0.5 text-xs font-medium ${
                          quality.status === 'pass'
                            ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-300'
                            : 'bg-amber-500/10 text-amber-700 dark:text-amber-300'
                        }`}>
                          {quality.status === 'pass' ? tx.practice.verified : tx.practice.reviewNeeded}
                          {typeof quality.score === 'number' ? ` · ${Math.round(quality.score * 100)}%` : ''}
                        </span>
                      )}
                      {pending && (
                        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-primary/10">
                          <div
                            className="h-full rounded-full bg-primary transition-[width] duration-500"
                            style={{ width: `${Math.max(4, item.progress || 0)}%` }}
                          />
                        </div>
                      )}
                    </div>
                  </div>
                  </button>
                  {!resultSelectionMode && (item.runId || !pending) && (
                    <div className="absolute right-2 top-2 flex items-center gap-1 rounded-md bg-card/90 p-0.5 opacity-80 shadow-sm backdrop-blur transition group-hover:opacity-100">
                      {!item.runId && (
                        <button
                          type="button"
                          onClick={() => void downloadOutput(item)}
                          disabled={downloadingOutputId === item.id || failed}
                          className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-40"
                          title={tx.downloadResult}
                          aria-label={`${tx.downloadResult}: ${item.title}`}
                        >
                          {downloadingOutputId === item.id
                            ? <span className="min-w-5 text-[10px] font-semibold tabular-nums">{downloadProgress[item.id] || 0}%</span>
                            : <Download className="h-3.5 w-3.5" />}
                        </button>
                      )}
                      {failed && item.runId && (
                        <button
                          type="button"
                          onClick={() => void retryTransformation(item)}
                          disabled={creatingRun}
                          className="rounded-md p-1.5 text-muted-foreground hover:bg-primary/10 hover:text-primary disabled:opacity-40"
                          title={tx.retry}
                          aria-label={`${tx.retry}: ${item.title}`}
                        >
                          <RefreshCw className={`h-3.5 w-3.5 ${creatingRun ? 'animate-spin' : ''}`} />
                        </button>
                      )}
                      <Popover
                        open={deletePopoverId === item.id}
                        onOpenChange={(open) => setDeletePopoverId(open ? item.id : null)}
                      >
                        <PopoverTrigger asChild>
                          <button
                            type="button"
                            disabled={deletingOutputId === item.id}
                            className="rounded-md p-1.5 text-muted-foreground hover:bg-destructive/10 hover:text-destructive disabled:opacity-40"
                            title={tx.deleteResult}
                            aria-label={`${tx.deleteResult}: ${item.title}`}
                          >
                            {deletingOutputId === item.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                          </button>
                        </PopoverTrigger>
                        <PopoverContent align="end" side="left" sideOffset={8} className="w-64 p-3">
                          <p className="text-sm font-semibold">{pending ? `${tx.cancelTask}?` : tx.deleteResultQuestion}</p>
                          <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                            {pending
                              ? `“${item.title}” ${tx.practice.checkpointStop}`
                              : `“${item.title}” ${tx.practice.historyDelete}`}
                          </p>
                          <div className="mt-3 flex justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => setDeletePopoverId(null)}
                              className="rounded-md border border-border px-2.5 py-1.5 text-xs font-semibold hover:bg-muted"
                            >
                              {tx.practice.cancel}
                            </button>
                            <button
                              type="button"
                              onClick={() => void deleteOutput(item)}
                              className="rounded-md bg-destructive px-2.5 py-1.5 text-xs font-semibold text-destructive-foreground hover:bg-destructive/90"
                            >
                              {pending ? tx.cancelTask : tx.deleteResult}
                            </button>
                          </div>
                        </PopoverContent>
                      </Popover>
                    </div>
                  )}
                </div>
              );
            })}
            {outputs.length === 0 && (
              <div className="rounded-lg border border-dashed border-border p-4 text-center">
                <Sparkles className="mx-auto h-7 w-7 text-muted-foreground" />
                <p className="mt-2 text-sm font-semibold">{tx.learningResults}</p>
                <p className="mt-1 text-xs text-muted-foreground">{tx.emptyResults}</p>
              </div>
            )}
          </div>
        </aside>
      </div>

      {studyModalOpen && selectedOutput && (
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
            <AlertDialogTitle>{tx.deleteResultQuestion}</AlertDialogTitle>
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
}
