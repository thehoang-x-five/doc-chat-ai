import { AudioLines, BookOpen, Brain, CalendarDays, ClipboardList, FileText, GraduationCap, GitCompare, HelpCircle, Layers3, ListChecks, Map as MapIcon, NotebookPen, PencilLine, Sparkles, Workflow } from 'lucide-react';

export type TransformationId =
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
export type SummaryLevel = 'short' | 'standard' | 'detailed';

export type TransformationConfig = {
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

export const summaryLevels: Array<{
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

export const summaryPrompt = (level: SummaryLevel) =>
  summaryLevels.find((item) => item.id === level)?.prompt || summaryLevels[1].prompt;

export const transformations: TransformationConfig[] = [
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
