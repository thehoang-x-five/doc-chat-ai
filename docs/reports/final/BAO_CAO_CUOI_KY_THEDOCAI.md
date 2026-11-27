# CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI VÀ BÀI TOÁN NGHIÊN CỨU

## 1.1. Giới thiệu đề tài

Đề tài “Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân” nghiên cứu cách tổ chức một trợ lý học tập có khả năng phối hợp nhiều vai trò xử lý, làm việc trên nguồn học liệu cụ thể và đưa ra đề xuất có căn cứ. Sản phẩm hiện thực mang tên TheDocAI, cung cấp môi trường web để quản lý học liệu, đặt câu hỏi, kiểm tra trích dẫn, tạo nội dung ôn tập và xem đề xuất học tiếp. Trọng tâm nghiên cứu không nằm ở việc bổ sung thật nhiều tính năng web, mà ở mối liên hệ giữa thu thập bằng chứng, kiểm chứng nhận định và lựa chọn hành động học tập.

Một câu hỏi học tập phức tạp thường vượt quá khả năng của thao tác tìm đoạn văn gần nghĩa rồi đưa toàn bộ đoạn đó cho mô hình ngôn ngữ. Người học có thể yêu cầu đối chiếu bài giảng, đọc bảng tính, giải thích hình minh họa, phân biệt mâu thuẫn giữa nguồn và lập kế hoạch phù hợp với lịch sử làm bài. Mỗi yêu cầu đặt ra một loại điều kiện đúng khác nhau: dữ kiện phải có nguồn; hình phải được hiểu từ dữ liệu ảnh; bảng phải giữ cấu trúc; đề xuất cá nhân phải dựa trên quan sát của đúng người học. Một câu trả lời trôi chảy chưa đáp ứng đồng thời các điều kiện này.

Báo cáo trình bày bài toán, cơ sở lý thuyết, phân tích yêu cầu, kiến trúc, hiện thực và đánh giá của TheDocAI đến ngày 26/11/2026. Trọng tâm là cơ chế phối hợp tác tử có kiểm soát, bằng chứng đa phương thức và quyết định học tập dựa trên quan sát cá nhân. Các kết quả thành phần và kiểm thử tích hợp được trình bày theo đúng phạm vi đo, không đồng nhất thiết kế kiến trúc với bằng chứng cải thiện chất lượng.

## 1.2. Lý do chọn đề tài

Học liệu số có thể gồm văn bản trong PDF, trang slide, bảng dữ liệu, ảnh chứa sơ đồ và bản ghi âm. Nếu tất cả được chuyển thành một chuỗi văn bản, thông tin về bố cục, quan hệ hàng–cột và nội dung thị giác có thể bị mất. Ngược lại, chỉ gửi ảnh cho một mô hình thị giác cũng không giải quyết việc truy tìm đúng nguồn trong kho, quản lý phiên bản hoặc định vị lại bằng chứng. Vì vậy, đa phương thức cần được thể hiện xuyên suốt quá trình tiếp nhận, biểu diễn, lập chỉ mục, truy hồi và kiểm chứng.

Về tương tác học tập, người dùng cần biết hệ thống đang dựa vào đâu và phần nào chưa đủ căn cứ. Một cơ chế từ chối toàn bộ bằng câu mẫu có thể an toàn về hình thức nhưng làm mất các kết luận đã được nguồn hỗ trợ. Đề tài lựa chọn hướng trả lời từng phần có kiểm chứng: giữ phần có căn cứ, nêu đúng khoảng trống và chỉ đề xuất hành động thay thế trong giới hạn cho phép.

Về cá nhân hóa, lịch sử hội thoại không tự trở thành bằng chứng đánh giá năng lực. Hệ thống cần phân biệt lời người dùng tự kể, kết quả quiz được máy chủ chấm và tự đánh giá flashcard. Chỉ khi số quan sát, mức tin cậy và chủ đề phù hợp mới có thể xếp hạng hành động học tập. Khi chưa đủ dữ liệu, đề xuất bài chẩn đoán ngắn phù hợp hơn việc khẳng định người học yếu một khái niệm cụ thể.

## 1.3. Mục tiêu và câu hỏi nghiên cứu

### 1.3.1. Mục tiêu tổng quát

Xây dựng và đánh giá một kiến trúc Evidence–Critic Multi-Agent RAG có mức tự chủ được ràng buộc bởi bằng chứng, quyền truy cập và ngân sách thực thi; từ đó hỗ trợ phân tích học liệu đa phương thức và đề xuất bước học tiếp có thể giải thích, truy vết và phê duyệt.

### 1.3.2. Mục tiêu cụ thể

• Xây dựng biểu diễn bằng chứng thống nhất, giữ nguồn, phiên bản, modality và vị trí như trang, vùng ảnh, sheet/ô hoặc khoảng thời gian.

• Tổ chức bốn vai trò: điều phối; thu thập bằng chứng đa phương thức; kiểm chứng; quyết định học tập có điều kiện.

• Bảo toàn đường Chat đơn giản và RAG một bước; chỉ khởi chạy quy trình đa tác tử khi yêu cầu cần nhiều bước hoặc trạng thái người học.

• Kiểm tra các nhận định factual trước phát hành; giới hạn số vòng sửa và truy hồi bổ sung; lưu được kết quả và dấu vết thực thi.

• Mô hình hóa tín hiệu học tập có nguồn, xếp hạng hành động và yêu cầu phê duyệt với thay đổi dài hạn hoặc hành động cần đồng ý.

• Xây dựng protocol thực nghiệm có cấu hình khóa, dữ liệu tách biệt, kết quả lỗi và giới hạn kết luận rõ ràng.

Bảng 1.1. Câu hỏi nghiên cứu và bằng chứng cần thu thập

| Mã | Câu hỏi | Phép kiểm phù hợp |
|---|---|---|
| RQ1 | Bằng chứng ảnh/bảng native có cải thiện truy hồi so với chỉ văn bản không? | Recall@k, Hit@k và phân tích theo nhóm modality trên cùng candidate/corpus |
| RQ2 | Critic và truy hồi bổ sung có giảm nhận định không được hỗ trợ mà không từ chối quá mức không? | Precision/Recall/F1 phát hiện lỗi, citation support, tỷ lệ từ chối đúng/sai và ablation |
| RQ3 | Điều phối đa tác tử có hoàn thành yêu cầu nhiều bước tốt hơn Hybrid RAG trong ngân sách so sánh được không? | Task Completion, lỗi tool/plan, latency/token và đối sánh cùng đầu vào |
| RQ4 | Trạng thái học có nguồn giúp quyết định tuân thủ chủ đề, thời gian và phê duyệt như thế nào? | Dự đoán tương tác tiếp theo; kiểm ràng buộc; nhãn chuyên gia cho chất lượng hành động ở giai đoạn tiếp theo |

Các giả thuyết nghiên cứu xem xét đồng thời chất lượng và chi phí xử lý. Việc bổ sung kênh ảnh, bảng hoặc tăng số bước điều phối có thể mở rộng phạm vi bằng chứng nhưng cũng làm tăng nhiễu, lượng token và thời gian phản hồi. Vì vậy, thực nghiệm phân tích cả mức cải thiện lẫn các trường hợp suy giảm chất lượng.

## 1.4. Đối tượng, phạm vi và giới hạn

Đối tượng kỹ thuật là các yêu cầu học tập trên kho học liệu thuộc workspace, các bằng chứng được truy hồi và các quan sát học tập của chính người sử dụng. Đối tượng nghiên cứu gồm chất lượng truy hồi, kiểm chứng nhận định, điều phối tác vụ và tính hợp lệ của quyết định có ràng buộc. Nhóm không huấn luyện một mô hình nền mới và không xem các thư viện OCR, ASR hoặc embedding là đóng góp thuật toán tự phát triển.

Phạm vi đa phương thức hiện thực gồm văn bản, hình ảnh native và bảng có cấu trúc. Audio được khai thác chủ yếu bằng bản phiên âm có timestamp; YouTube theo transcript. Video đầu vào mới đang bị vô hiệu hóa; bản ghi video cũ chỉ có đường tương thích dựa trên transcript/keyframe. Hệ thống chưa có embedding waveform hoặc video liên tục. Việc xuất video bài giảng là chức năng sinh đầu ra, không chứng minh hệ thống đã hiểu video đầu vào một cách native.

Phạm vi cá nhân hóa là hỗ trợ lựa chọn bước học tiếp, không tự động quyết định thay người học trong mọi trường hợp. Chưa có thử nghiệm nhân quả đủ điều kiện để khẳng định tăng điểm thi hoặc learning gain. Các điểm priority, confidence và expected benefit hiện có là heuristic theo thuật toán, không phải xác suất hiệu quả học tập đã được hiệu chuẩn.

## 1.5. Phương pháp thực hiện

Nhóm kết hợp phương pháp phát triển hệ thống với nghiên cứu thực nghiệm. Trước hết, bài toán được phân rã thành hợp đồng đầu vào/đầu ra và điều kiện an toàn; sau đó hiện thực một lát cắt tích hợp từ upload đến truy hồi, kiểm chứng và lưu quyết định. Các thay đổi được kiểm bằng unit test, integration test, phép kiểm HTTP/DB và trình duyệt có phạm vi rõ. Thực nghiệm chất lượng được tách thành các module để tránh lấy một điểm tổng hợp che khuất nguyên nhân lỗi.

Dữ liệu và cấu hình thực nghiệm được quản lý bằng tệp kê khai, seed, mã kiểm tra toàn vẹn và phiên bản phương pháp. Các phép so sánh sử dụng cùng câu hỏi, nguồn và mô hình trong phạm vi ngân sách đã xác định. Kết quả trên tập phát triển, tập kiểm tra và kiểm thử triển khai được thống kê riêng để bảo đảm tính nhất quán khi phân tích.

## 1.6. Ý nghĩa và đóng góp của đề tài

Về kỹ thuật, đề tài tích hợp thông tin xuất xứ đa phương thức, kế hoạch thực thi có kiểu, kiểm chứng nhận định, lưu trạng thái và cơ chế phê duyệt trong một ứng dụng học tập. Về nghiên cứu, nhóm khảo sát mối quan hệ giữa chất lượng đầu ra và chi phí điều phối, qua đó xác định điều kiện sử dụng phù hợp cho từng thành phần.

Kế thừa hướng truy hồi ảnh và văn bản của MuRAG [2], đề tài mở rộng chuỗi xử lý sang định vị bằng chứng trong học liệu, kiểm chứng nội dung và hỗ trợ lựa chọn hành động học tập cá nhân. Sự kết hợp này được khảo sát trong môi trường học liệu do người dùng quản lý và được đánh giá qua các thí nghiệm thành phần.

## 1.7. Bố cục báo cáo

Chương 1 giới thiệu bài toán và mục tiêu. Chương 2 trình bày cơ sở lý thuyết và nghiên cứu liên quan. Chương 3 phân tích yêu cầu và ca sử dụng. Chương 4 mô tả kiến trúc, thuật toán và dữ liệu. Chương 5 trình bày hiện thực và giao diện lập trình. Chương 6 tổng hợp thực nghiệm cùng giới hạn kết luận. Chương 7 nêu kết quả, hạn chế và hướng phát triển.

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ NGHIÊN CỨU LIÊN QUAN

## 2.1. Mô hình ngôn ngữ lớn và sinh có tăng cường truy hồi

Mô hình ngôn ngữ lớn sinh văn bản theo ngữ cảnh nhưng không mặc định cung cấp xuất xứ cho từng nhận định. RAG kết hợp mô hình sinh với bộ nhớ truy hồi bên ngoài [1]. Trong bài toán của đề tài, kho học liệu theo workspace đóng vai trò nguồn có thể cập nhật và kiểm quyền; đầu ra cần giữ liên kết về đơn vị bằng chứng, không chỉ dựa vào tri thức nằm trong tham số model.

Ở mức hệ thống, chất lượng RAG phụ thuộc cả truy hồi và diễn giải. Một đoạn gần nghĩa chưa chắc chứa đáp án; một nguồn đúng vẫn có thể bị mô hình đọc sai. Do đó, nhóm phân biệt truy hồi được tài liệu liên quan, trích đúng vị trí và xác minh nhận định. Ba điều kiện được đo riêng, thay vì coi có marker trích dẫn là đã đúng về nội dung.

## 2.2. Truy hồi thưa, truy hồi vector và hợp nhất thứ hạng

Truy hồi thưa phù hợp với từ khóa, tên thuật ngữ và các giá trị cần đối sánh chính xác. Truy hồi vector hỗ trợ nhận diện những cách diễn đạt tương đương về ngữ nghĩa. TheDocAI sử dụng PostgreSQL Full Text Search với chỉ mục GIN cho kênh từ vựng; tên định danh tương thích của kênh là bm25. Bộ BM25 viết bằng Python được sử dụng trong cấu hình đối chứng hoặc dự phòng có điều kiện.

Các kênh có thang điểm khác nhau nên hệ thống kết hợp theo thứ hạng thay vì cộng trực tiếp điểm cosine với điểm full-text. Công thức weighted Reciprocal Rank Fusion được dùng để mô tả nguyên tắc hợp nhất:

RRF(d) = Σ_c w_c / (k + rank_c(d))

Trong đó c là kênh truy hồi, w_c là trọng số và k là hằng số làm trơn thứ hạng. Tài liệu chỉ nhận đóng góp từ những kênh có chứa nó trong tập kết quả. Trọng số hợp nhất được xác định trong cấu hình thực nghiệm. Cơ chế này giảm sự phụ thuộc vào thang điểm của từng kênh, nhưng vẫn có thể đưa ứng viên ít liên quan lên cao khi trọng số chưa phù hợp với câu hỏi.

Bộ xếp hạng lại sử dụng cặp câu hỏi–ứng viên để điều chỉnh thứ tự kết quả sau truy hồi. Thành phần này được cung cấp như một công cụ dùng chung cho quy trình RAG và tác tử bằng chứng. Số lượng ứng viên và thời gian xử lý được giới hạn trong ngân sách thực thi.

## 2.3. Đa phương thức: biểu diễn, truy hồi và suy luận

Trong đề tài, “đa phương thức” có ba mức cần phân biệt. Mức thứ nhất là tiếp nhận nhiều loại tệp. Mức thứ hai là giữ cấu trúc hoặc biểu diễn riêng cho modality, thay vì chỉ flatten sang text. Mức thứ ba là truy hồi và sử dụng trực tiếp bằng chứng phù hợp khi sinh câu trả lời. Chỉ mức thứ nhất chưa đủ chứng minh native multimodal RAG.

CLIP học biểu diễn liên kết ảnh–văn bản để hỗ trợ đối sánh chéo phương thức [7]. Hệ thống sử dụng bộ mã hóa CLIP đã huấn luyện cho ảnh và câu truy vấn. Bảng được lưu dưới dạng tài sản có cấu trúc, có chỉ mục riêng và vị trí sheet, ô hoặc trang; biểu diễn văn bản của bảng đồng thời phục vụ truy hồi từ vựng và vector.

MultiModalQA cung cấp bài toán hỏi đáp kết hợp văn bản, bảng và ảnh [3]. Nhóm sử dụng tập dữ liệu này để đánh giá khả năng tìm bằng chứng trong tập ứng viên của từng câu hỏi. Phạm vi đánh giá tập trung vào truy hồi; chất lượng sinh đáp án trên toàn kho học liệu được xem là một bài toán đánh giá riêng.

## 2.4. Tác tử, công cụ và mức tự chủ có ràng buộc

Một tác tử trong kiến trúc được xác định bởi mục tiêu, trạng thái quan sát, tập hành động hợp lệ và cơ chế lựa chọn bước tiếp theo. Công cụ thực hiện các thao tác chuyên biệt như truy hồi, OCR hoặc chấm quiz theo hợp đồng đầu vào–đầu ra. Trong TheDocAI, bốn tác tử đảm nhiệm bốn vai trò nghiệp vụ; cơ chế ra quyết định của từng vai trò kết hợp luật, thuật toán xếp hạng và mô hình ngôn ngữ.

ReAct là một hướng nghiên cứu kết hợp reasoning và hành động trong tương tác với môi trường [6]. Đề tài tiếp thu nhu cầu quan sát kết quả tool rồi điều chỉnh bước xử lý, nhưng không sao chép công thức huấn luyện hay công bố đã tái lập ReAct. Runtime chỉ lưu kế hoạch, hành động, bằng chứng và tóm tắt lý do có cấu trúc; không lưu hoặc công bố chuỗi suy nghĩ nội bộ.

Mức tự chủ hiện hành được giới hạn bởi registry, typed plan và policy. Planner chủ yếu là logic lập kế hoạch có cấu trúc trên tập task cho phép. P3 không phải hệ thống sinh mã tùy ý, tự thêm tool hoặc tự mở rộng quyền. Người dùng và quản trị viên vẫn kiểm soát nguồn, model, workspace và các hành động cần đồng ý.

## 2.5. Kiểm chứng, tự phản hồi và truy hồi sửa sai

Self-RAG nghiên cứu việc học cách lựa chọn truy hồi và tự phê bình bằng tín hiệu phản hồi của mô hình [4]. CRAG đánh giá chất lượng kết quả truy hồi để kích hoạt hành động sửa [5]. Đề tài vận dụng các nguyên tắc tự kiểm và truy hồi sửa sai ở tầng điều phối, thông qua những bước xử lý có ngân sách và tập hành động xác định.

Critic của đề tài tiếp nhận draft và evidence, phân biệt nhận định factual, khuyến nghị, giới hạn và thao tác quy trình. Nhận định factual phải có bằng chứng hợp lệ; các câu như “chưa đủ dữ liệu để xác định điểm yếu” không bị đánh đồng với một kết luận factual rằng tài liệu không chứa thông tin đó. Cách phân biệt này giúp tránh từ chối toàn bộ chỉ vì chưa đáp ứng được một phần yêu cầu.

Các hành động của Critic được giới hạn ở accept, revise, retrieve_more hoặc refuse. Nếu cần sửa, draft mới phải qua kiểm chứng lại. Nếu không còn ngân sách, hệ thống không tiếp tục vòng lặp vô hạn; chỉ có thể phát hành phần đã được xác minh và vượt qua các gate tương ứng hoặc từ chối có phạm vi.

## 2.6. Trạng thái người học và đề xuất hành động

Trạng thái người học là một ước lượng từ lịch sử quan sát, không phải nhãn đúng tuyệt đối về năng lực. Quiz được máy chủ chấm có xuất xứ khác với thẻ ghi nhớ do người dùng tự đánh giá. Các nguồn này cần giữ loại, thời điểm, trọng số và chủ đề. Bộ nhớ hội thoại đã được phê duyệt cũng không thay thế kết quả đánh giá có nguồn.

Hồ sơ người học sử dụng làm trơn Beta(1,1) để hạn chế ước lượng cực đoan khi số lượt làm bài còn ít. Cách tổng hợp này sử dụng điểm và số quan sát, chưa mô hình hóa quá trình chuyển trạng thái kiến thức như Bayesian Knowledge Tracing. Mô hình logistic trong thực nghiệm Cognitive Tutor đóng vai trò đối chứng cho chất lượng dự đoán từ lịch sử tương tác.

Quyết định gồm action, concept, thời lượng, priority, lý do và phương án thay thế. Chất lượng quyết định có nhiều tầng: hợp lệ về quyền và ngân sách; tuân thủ yêu cầu; được chuyên gia đánh giá phù hợp; và có tác động học tập đo được. Các phép đo hiện có mới cung cấp bằng chứng cho một phần các tầng đầu, chưa có cơ sở suy ra tầng hiệu quả giáo dục.

## 2.7. Tổng hợp nghiên cứu liên quan

Bảng 2.1. Vị trí của đề tài so với các hướng liên quan

| Hướng | Nội dung tham khảo | Điểm đề tài cần kiểm chứng thêm |
|---|---|---|
| RAG [1] | Ghép bộ nhớ truy hồi và mô hình sinh | Nguồn có ACL, định vị và kiểm từng nhận định |
| MuRAG [2] | Truy hồi tăng cường bằng ảnh và văn bản | Kết hợp provenance học liệu và workflow học tập |
| MultiModalQA [3] | Hỏi đáp qua text/table/image | Đo retrieval và QA đúng scorer, tránh suy từ pilot |
| Self-RAG [4] | Truy hồi và tự phản hồi được học | Adaptation runtime khác tái lập mô hình gốc |
| CRAG [5] | Kiểm chất lượng retrieval và sửa | Giới hạn phạm vi nguồn nội bộ và ngân sách |
| ReAct [6] | Liên kết hành động và quan sát | Tự chủ có registry/ACL, không có tool tùy ý |
| MAIN-RAG [9] | Nhiều Agent lọc tài liệu theo cơ chế thích ứng | Không thay benchmark paper bằng các cấu hình nội bộ |
| Knowledge tracing / learner replay [10] | Ước lượng trạng thái từ tương tác | Trạng thái dự đoán khác nhãn hành động tối ưu |

MAIN-RAG sử dụng nhiều tác tử để lọc và đánh giá tài liệu truy hồi theo cơ chế thích ứng [9]. Đề tài tham khảo cách phân công vai trò trong xử lý bằng chứng, đồng thời bổ sung trạng thái người học và cơ chế phê duyệt hành động. Các cấu hình P0–P3 của TheDocAI được đánh giá như những biến thể của phương pháp đề xuất.

### 2.7.1. Năm phương pháp đối chiếu

Năm phương pháp đối sánh được lựa chọn theo ba trục đề tài: SAKT cho trạng thái người học; RAG cho hỏi đáp có nguồn; ReAct cho vòng sử dụng công cụ; MM-ReAct cho phân tích đa phương thức; Magentic-One cho điều phối chuyên gia. Mỗi phương pháp được đánh giá trên nhiệm vụ phù hợp, với các điều chỉnh được công bố thay vì coi tất cả là cùng một mô hình hỏi đáp.

Bảng 2.2. Phạm vi đối chiếu năm phương pháp nghiên cứu

| Phương pháp | Cơ chế | Bản triển khai đánh giá | Nhiệm vụ |
|---|---|---|---|
| SAKT, 2019 [12] | Attention trên chuỗi học tập | Tái triển khai PyTorch; cùng split người học | Dự đoán tương tác kế tiếp |
| RAG, 2020 [1] | Truy hồi và sinh đáp án | Bản một lần retrieval dùng model cloud chung | QA có bằng chứng |
| ReAct, 2023 [6] | Hành động, công cụ và quan sát | Vòng chỉ đọc, nguồn và số bước giới hạn | Agent dùng công cụ |
| MM-ReAct, 2023 [13] | Điều phối phân tích đa phương thức | Model vision đọc ảnh gốc thay dịch vụ expert | Agent đọc ảnh và văn bản |
| Magentic-One, 2024 [14] | Lead, sổ nhiệm vụ và chuyên gia | Bản chỉ đọc, chuyên gia riêng chạy tuần tự | Phối hợp và tổng hợp task |

Các bản triển khai điều chỉnh phục vụ đối sánh cơ chế trong điều kiện nguồn và ngân sách chung, không nhận là tái lập checkpoint hoặc toàn bộ môi trường gốc. Self-RAG, CRAG và MAIN-RAG thuộc nghiên cứu liên quan. Thiết kế, dữ liệu và các kết quả định lượng của năm phương pháp được trình bày ở Chương 6.

## 2.8. Khoảng trống và định hướng tiếp cận

Khoảng trống nhóm lựa chọn là sự phối hợp giữa bằng chứng có định vị, kiểm chứng nhận định và quyết định học tập có ràng buộc trong cùng một workflow. Bài toán chưa được giải quyết chỉ bằng một tập prompt: còn cần hợp đồng dữ liệu, quản lý phiên bản, điều kiện phát hành và kiểm soát side effect. Tuy nhiên, tính đầy đủ kỹ thuật cũng chưa đủ chứng minh hiệu quả của kiến trúc.

Định hướng đánh giá gồm đối sánh với Direct LLM, truy hồi đơn kênh và Hybrid RAG, đồng thời khảo sát riêng vai trò của đồ thị, bằng chứng đa phương thức và Critic. Phân tích loại bỏ thành phần giúp xác định mức đóng góp về chất lượng, độ trễ và chi phí của từng cơ chế.

## 2.9. Phân biệt vòng lặp tác tử, tác tử phụ và nhóm tác tử

Một vòng lặp tác tử là đơn vị ra quyết định trong một phiên làm việc. Từ mục tiêu, ngữ cảnh và kết quả công cụ đã có, tác tử chọn hành động tiếp theo, quan sát kết quả và quyết định tiếp tục hay kết thúc. Vòng lặp không đồng nghĩa với việc gọi lại mô hình vô hạn: mỗi bước chịu giới hạn quyền, số lần gọi công cụ, token, thời gian và điều kiện dừng. Quyền tự chủ trong đề tài được hiểu là quyền lựa chọn hành động trong miền cho phép, không phải quyền tự mở rộng công cụ hoặc truy cập dữ liệu ngoài phạm vi.

Tác tử phụ mô tả quan hệ ủy nhiệm giữa một tác tử gọi và tác tử nhận việc. Một phần việc được giao cùng đầu vào và yêu cầu đầu ra; tác tử nhận việc có thể có ngữ cảnh riêng rồi trả kết quả về bên gọi. Ngược lại, nhóm tác tử có thêm trạng thái công việc chung, quan hệ phụ thuộc và kênh trao đổi giữa các thành viên. Các thành viên không chỉ là những đoạn văn được một mô hình đóng vai: mỗi thành viên có phiên thực thi, mô hình, lịch sử hành động và tập công cụ riêng.

TheDocAI phân biệt nhóm tác tử do người dùng cấu hình với bốn vai trò xử lý nội bộ của quy trình hỏi đáp. Coordinator, Evidence, Critic và Learning Decision là các trách nhiệm trong chuỗi lập kế hoạch, thu thập căn cứ, kiểm chứng và tư vấn học tập. Một nhóm do người dùng tạo có thể gồm trưởng nhóm, chuyên viên phân tích và người kiểm tra; các thành viên đó sử dụng cùng các dịch vụ bằng chứng và kiểm chứng nhưng không bị đồng nhất với bốn vai trò nội bộ.

Sự phân biệt này quyết định cách đánh giá. Chất lượng của nhóm phải được đo bằng mức hoàn thành nhiệm vụ, chất lượng kết quả từng việc và bản tổng hợp cuối trong tổng ngân sách xác định. Việc có nhiều tác tử hoạt động hoặc có trao đổi giữa các thành viên chỉ chứng minh cơ chế phối hợp tồn tại, chưa chứng minh phối hợp hiệu quả hơn một tác tử.

# CHƯƠNG 3. PHÂN TÍCH YÊU CẦU VÀ ĐẶC TẢ CA SỬ DỤNG

## 3.1. Bối cảnh sử dụng và tác nhân

Hệ thống phục vụ người học quản lý nguồn và tự học trong từng workspace. Workspace là ranh giới cộng tác và cấp quyền trên học liệu; dữ liệu người học, bộ nhớ cá nhân và Agent Run còn có ranh giới sở hữu riêng. Một thành viên được xem tài liệu chung không mặc nhiên được xem mọi kết quả đánh giá hoặc quyết định riêng của thành viên khác.

Bảng 3.1. Tác nhân và phạm vi trách nhiệm

| Tác nhân | Chức năng chính | Ranh giới quyền |
|---|---|---|
| Khách | Đăng ký, đăng nhập, OTP, Google OAuth | Chưa được truy cập tài nguyên workspace chỉ vì biết UUID |
| Người dùng | Chat, Study, bộ nhớ, cấu hình AI và hồ sơ | Có phiên hợp lệ và kiểm quyền theo từng đối tượng |
| OWNER | Quản lý cấu hình workspace và thành viên | Kiểm lại quyền khi chờ khóa; không tự bỏ invariant chủ sở hữu |
| EDITOR | Thao tác học liệu theo quyền ghi | Không được quản lý membership như OWNER |
| VIEWER | Đọc tài nguyên được phép | Không được ghi học liệu hoặc thay cấu hình trái quyền |
| ADMIN | Quản trị tài khoản/workspace và monitoring theo API | Không mặc nhiên bỏ owner ACL của Agent/Memori |
| Dịch vụ ngoài | OAuth, SMTP, AI và TTS | Có thể lỗi, hết quota hoặc thay đổi khả năng cung cấp |

Các tác nhân nghiệp vụ tương tác với hệ thống thông qua giao diện hoặc API. Worker, bộ lập lịch và cơ sở dữ liệu thuộc hạ tầng xử lý nội bộ. Phạm vi hiện thực tập trung vào người học và các vai trò quản lý workspace; chưa xây dựng vai trò giảng viên độc lập như trong một hệ thống quản lý đào tạo.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/6753103f167c7191.png)

Hình 3.1. Sơ đồ ca sử dụng tổng quan và các tác nhân của TheDocAI

## 3.2. Yêu cầu chức năng theo mục tiêu nghiên cứu

Bảng 3.2. Các nhóm yêu cầu chức năng

| Nhóm | Yêu cầu | Đầu ra có thể quan sát |
|---|---|---|
| Học liệu đa phương thức | Nhận nguồn, chuẩn hóa và lập chỉ mục theo modality | Version, chunk, asset và capability |
| Phân tích có bằng chứng | Truy hồi đúng scope, trả lời và định vị nguồn | Answer, citation và EvidenceBundle |
| Điều phối đa tác tử | Phân rã task hợp lệ, gọi tool và quan sát kết quả | Plan, step, tool call và trạng thái run |
| Kiểm chứng | Kiểm factual claim, citation và policy | Verdict, hành động sửa/truy hồi thêm/từ chối |
| Cá nhân hóa | Đọc hồ sơ riêng, chẩn đoán hoặc xếp hạng hành động | Recommendation, lý do và alternatives |
| Human-in-the-loop | Chờ duyệt hành động theo policy | Approval và Job tạo đúng một lần khi được đồng ý |
| Study | Tạo, luyện tập, lưu tiến độ và xuất sản phẩm | Quiz, flashcard, artifact và bản xuất |
| Quan sát hệ thống | Reload trace, thống kê và báo lỗi rõ | Event có sequence, usage và trạng thái UI |

Quản lý tài khoản, cấu hình mô hình và thông báo cung cấp nền tảng vận hành cho các chức năng nghiên cứu. Hệ thống được phân tích thành 70 ca sử dụng, trình bày tại Mục 3.8. Các thao tác API hiện thực những chức năng này được mô tả trong Mục 5.9.

## 3.3. Yêu cầu phi chức năng và điều kiện kiểm chứng

### 3.3.1. Bảo mật và cô lập dữ liệu

Mỗi request được bảo vệ phải có phiên access hợp lệ, sid còn hiệu lực và user đang hoạt động. Tài nguyên workspace cần membership hiện hành; mutation cần vai trò phù hợp. Dữ liệu bộ nhớ, learner profile và trace cá nhân phải được scope theo user đã xác thực, không theo người tạo conversation dùng chung. Object media còn cần kiểm namespace owner/artifact, không chỉ kiểm hàng metadata ở database.

Bảng 3.3. Ranh giới chia sẻ và sở hữu tài nguyên

| Tài nguyên | Quyền thành viên | Quyền quản trị và giới hạn |
|---|---|---|
| Học liệu, danh mục | OWNER/EDITOR ghi; VIEWER đọc | Quản trị workspace qua API riêng; truy hồi giữ phạm vi nguồn |
| Hội thoại Chat dùng chung | Thành viên được đọc và tương tác theo chính sách workspace | Conversation không mặc định là tài nguyên riêng của tác giả |
| Study và bài làm | Người tạo sở hữu; VIEWER có thể tự học từ nguồn được đọc | OWNER workspace không tự có quyền bài làm của thành viên khác |
| Hồ sơ học, Agent Run, decision và approval | Chủ dữ liệu còn membership | Quyền ADMIN không thay điều kiện sở hữu của Agent |
| Bộ nhớ và notebook | Tách theo chủ thể và workspace | Một số API Memori cho phép ADMIN vẫn là thành viên workspace truy cập entity/fact của chủ thể khác theo ngoại lệ quản trị |
| API key và quyền CloudCode | Theo người dùng và quyền liên kết đã cấp | Email giống nhau không tự cấp quyền sử dụng tài khoản |
| Thông báo | Theo người nhận | Tạo thông báo quản trị tách khỏi quyền đọc inbox |

Đăng nhập ứng dụng bằng Google và liên kết CloudCode là hai mục đích xác thực khác nhau. Luồng đăng nhập tạo phiên ứng dụng; luồng liên kết cấp quyền sử dụng nguồn mô hình. Cơ chế OTP gắn mã với email và mục đích, giới hạn thời gian, số lần thử và chuyển trạng thái sử dụng một lần. Các ràng buộc này giúp duy trì danh tính và phạm vi quyền xuyên suốt API, worker và truy hồi.

Yêu cầu tiếp nhận nguồn bao gồm kiểm soát SSRF, kiểm tra lại đích chuyển hướng của URL, kiểm tra định dạng, dung lượng và chữ ký tệp. Thông tin xác thực được che trong phản hồi và tách khỏi dữ liệu dùng cho mô hình. Việc rà soát các đường tương thích cũ và thư viện phụ thuộc được tiếp tục trong giai đoạn hoàn thiện.

### 3.3.2. Tính nhất quán và khả năng phục hồi

Kết quả Chat cần liên kết đúng một nhánh hội thoại. Khi Edit thất bại, nhánh cũ không được bị thay hoặc tồn tại đồng thời với assistant lỗi mới. Message, citation và Agent Run terminal phải được phát hành cùng ranh giới giao dịch. Tác vụ học tập được stage trong Edit chỉ dispatch sau khi nhánh mới commit.

Quy trình nền có thể nhận tác vụ lặp hoặc bị gián đoạn khi tiến trình dừng. Thiết kế sử dụng quyền giữ xử lý có thời hạn, khóa chống lặp và điểm khôi phục để duy trì trạng thái nhất quán. Cơ chế phục hồi P3 áp dụng theo loại lượt chạy và số lần thử cho phép, với đơn vị khôi phục là bước xử lý thay vì từng token.

### 3.3.3. Hiệu năng và trải nghiệm

Yêu cầu đơn giản được phân tuyến sang đường xử lý ngắn nhằm giảm chi phí điều phối. Mỗi lượt chạy có giới hạn thời gian và tài nguyên. Trạng thái SSE thể hiện kết quả thực thi và kết quả kiểm chứng; giao diện phân biệt đang tải, rỗng, lỗi và dữ liệu đã lưu. Các thay đổi về tài khoản hoặc khóa API được đồng bộ với danh sách mô hình và thống kê liên quan.

Các chỉ số hiệu năng quan tâm gồm thời gian đến token đầu tiên, độ trễ p50/p95 và khả năng phục vụ đồng thời. Giới hạn thời gian cấu hình kiểm soát tài nguyên của từng lượt chạy; đánh giá tải lớn được bố trí trong các đánh giá vận hành mở rộng.

## 3.4. Các kịch bản nghiệp vụ trung tâm

### 3.4.1. Phân tích đa nguồn có yêu cầu cá nhân hóa

Người học chọn một số nguồn rồi yêu cầu đối chiếu khái niệm, dẫn chứng mâu thuẫn và đề xuất học tiếp trong một khoảng thời gian. Backend kiểm nguồn và quyền, phân tuyến Multi-Agent, lập plan và lấy bằng chứng. Nhánh learner chỉ được khởi chạy khi yêu cầu thực sự cần dữ liệu cá nhân. Draft phải phân biệt kết luận từ nguồn với đề xuất sắp xếp học. Critic kiểm lại từng nhận định trước khi lưu.

Khi học liệu đủ cho phần giải thích nhưng hồ sơ cá nhân còn ít quan sát, hệ thống trả phần phân tích có nguồn và đề xuất bài chẩn đoán hoặc kế hoạch tham khảo. Các khái niệm yếu chỉ được xác định khi có dữ liệu đánh giá phù hợp; phần đã được kiểm chứng vẫn được giữ trong câu trả lời.

### 3.4.2. Tạo nội dung học và ghi nhận quan sát

Người dùng tạo quiz từ nguồn được chọn, theo dõi Job đến khi có kết quả rồi làm bài trong viewer dùng chung. Client gửi từng đáp án theo thứ tự; máy chủ đọc đáp án DB, tự chấm và ghi observation. Sau đó người học có thể hỏi nên học gì tiếp. Chuỗi này cung cấp provenance nối từ câu hỏi và lượt làm đến learner signal và recommendation.

Flashcard khác quiz ở chỗ người học tự đánh dấu đã nhớ/cần ôn. Hệ thống lưu loại tín hiệu đó và thời điểm ôn thay vì coi mọi đánh giá là tương đương một bài kiểm tra khách quan. Cùng một idempotency key không được tạo nhiều quan sát khi mạng retry.

### 3.4.3. Phê duyệt kế hoạch và xử lý lại câu hỏi

Đề xuất có action cần đồng ý tạo approval pending, không tự phát tác vụ dài hạn. Chỉ chủ run còn membership được resolve. Cùng quyết định gửi lại phải trả kết quả cũ thay vì dispatch thêm Job. Với Edit, toàn bộ phản hồi thay nhánh được staging; ERROR, FAILED hoặc disconnect phải giữ nguyên nhánh cũ.

## 3.5. Yêu cầu dữ liệu và các miền nghiệp vụ

Dữ liệu của hệ thống được tổ chức theo các miền danh tính, học liệu, hội thoại, tác tử, học tập và bộ nhớ cá nhân. PostgreSQL lưu thông tin nghiệp vụ, vector và trạng thái xử lý; MinIO lưu tệp gốc và tài sản đa phương thức; Neo4j hỗ trợ quan hệ đồ thị. Redis được tách thành bộ nhớ đệm và hạ tầng hàng đợi. Thiết kế quan hệ gồm 78 bảng với 139 ràng buộc khóa ngoại, được trình bày chi tiết tại Mục 4.13.

Bảng 3.4. Các miền dữ liệu chính

| Miền | Bảng tiêu biểu | Vai trò |
|---|---|---|
| Danh tính/workspace | users, refresh_tokens, workspaces, workspace_users | Phiên và membership |
| Học liệu | documents, document_versions, chunks, citations | Nguồn, phiên bản, bằng chứng và liên kết câu trả lời |
| Native modality | multimodal_assets, multimodal_asset_embeddings, document_index_capabilities | Ảnh/bảng, vector riêng và trạng thái từng modality |
| Agent | agent_runs, agent_steps, agent_tool_calls, agent_evidence, agent_decisions | Kế hoạch và dấu vết thực thi |
| Cá nhân hóa | learning_concepts, learner_mastery, learning_observations, learning_goals, study_recommendations | Trạng thái và đề xuất có nguồn |
| Approval/outbox | human_approvals, workflow_outbox | Đồng ý của người dùng và phát sự kiện bền vững |
| Study | jobs, study_artifacts, study_quiz_sets, study_flashcard_decks | Vòng đời tạo và sử dụng nội dung học |
| Bộ nhớ | memori_pending_facts, memori_entity_facts, memori_fact_graph_links | Ứng viên, fact được dùng và đồng bộ graph |

Mỗi miền có trách nhiệm lưu trữ riêng nhưng được liên kết bằng định danh người dùng, workspace, tài liệu, phiên bản và lượt chạy. Dữ liệu cá nhân gắn với chủ sở hữu; học liệu cộng tác gắn với workspace. Ranh giới này chi phối việc kiểm quyền ở API, truy hồi bằng chứng và tổng hợp hồ sơ học tập.

## 3.6. Thiết kế hợp đồng API và khả năng truy vết

REST API dùng cho quản lý đối tượng và thao tác hữu hạn; SSE dùng cho tiến trình Chat. Mỗi nguồn giữ định danh để từ câu trả lời quay lại được evidence và locator. Agent event có schema_version, event_id, run_id và sequence; client khử trùng theo định danh/thứ tự thay vì nối mọi sự kiện nhận lại thành step mới.

Giao diện lập trình gồm 328 thao tác HTTP trên 271 URL, sử dụng 275 lược đồ OpenAPI để biểu diễn dữ liệu yêu cầu và phản hồi. Các nhóm chức năng gồm danh tính, workspace, học liệu, Chat, Agent, Study, bộ nhớ và quản trị. Các đường OAuth cũ và RAG tương thích được phân biệt với những API phục vụ luồng sử dụng chính.

## 3.7. Tiêu chí đánh giá chức năng và kiến trúc

Các tiêu chí chức năng tập trung vào tính nhất quán từ yêu cầu đến kết quả lưu trữ. Một câu trả lời cần thuộc đúng người dùng, không gian làm việc và nhánh hội thoại; các trích dẫn phải mở được nguồn tương ứng. Khi người dùng dừng hoặc chỉnh sửa câu hỏi, kết quả đến muộn không được ghi đè nhánh đang sử dụng. Tệp được tạo phải gắn với hội thoại và nguồn sinh ra nó, đồng thời được kiểm quyền khi xem hoặc tải.

Đối với nhóm tác tử, hệ thống phải thể hiện người giao, người nhận, nội dung công việc, phụ thuộc và kết quả. Một công việc không được ghi hoàn tất chỉ vì đã được xếp hàng hoặc đã kết thúc lời gọi mô hình. Trạng thái kết thúc của yêu cầu chung phải phân biệt đã trả lời, cần tiếp tục, bị hủy và lỗi thực thi. Đối với Sổ tay, nội dung trang và lịch sử trao đổi phải thuộc đúng trang và đúng người dùng; thao tác chèn nội dung phải phát hiện trang đã thay đổi.

Đánh giá chất lượng AI được tách khỏi các điều kiện kỹ thuật trên. Một giao dịch lưu thành công không chứng minh câu trả lời đúng; nhiều kiểm thử tự động đạt không thay thế đối sánh, loại bỏ thành phần hoặc đánh giá độc lập. Phạm vi thực nghiệm và mức kết luận tương ứng được trình bày trong Chương 6.

## 3.8. Đặc tả chi tiết các ca sử dụng

Các ca sử dụng được tổ chức theo nhóm nghiệp vụ. Mỗi đặc tả xác định tác nhân, tiền điều kiện, sự kiện kích hoạt, luồng chính, ngoại lệ, hậu điều kiện và quy tắc xử lý. Nhóm tương thích cuối chương mô tả các giao diện cũ còn được duy trì trong mã nguồn.

Bảng 3.5. Danh mục các ca sử dụng

| Mã | Tên Use Case | Tác nhân |
|---|---|---|
| UC-001 | Đăng ký tài khoản | Khách |
| UC-002 | Đăng nhập bằng mật khẩu | Khách |
| UC-003 | Xác minh email bằng OTP | Khách / người dùng |
| UC-004 | Khôi phục hoặc thay đổi mật khẩu | Người dùng / khách quên mật khẩu |
| UC-005 | Đăng nhập ứng dụng bằng Google | Khách; Google OAuth |
| UC-006 | Làm mới và kết thúc phiên | Người dùng đã đăng nhập |
| UC-007 | Xem hồ sơ và hoạt động tài khoản | Người dùng đã đăng nhập |
| UC-008 | Tạo, chọn và xem tổng quan workspace | Người dùng đã đăng nhập |
| UC-009 | Quản lý cấu hình và vòng đời workspace | OWNER; thành viên rời workspace |
| UC-010 | Quản lý thành viên và vai trò workspace | OWNER |
| UC-011 | Tải tệp và xác nhận presigned upload | OWNER / EDITOR trong workspace |
| UC-012 | Nhập học liệu từ URL | OWNER / EDITOR |
| UC-013 | Duyệt kho, đọc và tải học liệu | Thành viên workspace |
| UC-014 | Lưu trữ, khôi phục và xóa học liệu | Người có quyền ghi học liệu |
| UC-015 | Lập chỉ mục lại và làm giàu đa phương thức | Người có quyền ghi; worker xử lý |
| UC-016 | Tổ chức danh mục học liệu | Thành viên có quyền tương ứng |
| UC-017 | Quản lý hội thoại và ghi chú | Thành viên workspace |
| UC-018 | Hỏi đáp và theo dõi câu trả lời Chat | Thành viên workspace; provider AI |
| UC-019 | Sửa câu hỏi và thay thế nhánh hội thoại | Người dùng có quyền sửa tin nhắn USER |
| UC-020 | Kiểm tra trích dẫn và tìm lịch sử trò chuyện | Thành viên workspace |
| UC-021 | Theo dõi tiến trình và kiểm chứng đa tác tử | Chủ Agent Run còn membership |
| UC-022 | Phê duyệt hành động học tập do Agent đề xuất | Chủ yêu cầu phê duyệt |
| UC-023 | Khám phá model và chọn Auto hoặc thủ công | Người dùng đã đăng nhập |
| UC-024 | Cấu hình và kiểm tra API key cá nhân | Người dùng đã đăng nhập |
| UC-025 | Liên kết tài khoản CloudCode qua OAuth | Người dùng; Google OAuth |
| UC-026 | Quản lý tài khoản và quyền chia sẻ CloudCode | Người dùng có quyền trên account |
| UC-027 | Quản lý trạng thái provider và sinh nội dung trực tiếp | Người dùng có quyền tương ứng |
| UC-028 | Tạo tác vụ chuyển đổi học liệu bằng AI | Thành viên có quyền tạo Study |
| UC-029 | Theo dõi, hủy, thử lại và xóa tác vụ | Chủ tác vụ / người có quyền theo service |
| UC-030 | Quản lý thư viện sản phẩm học tập | Thành viên có quyền tương ứng |
| UC-031 | Tạo, làm và chấm Quiz | Người học có quyền bộ câu hỏi |
| UC-032 | Học và ôn thẻ ghi nhớ | Người học có quyền bộ thẻ |
| UC-033 | Chỉnh sửa AI, theo dõi tiến độ và lưu sổ tay | Người dùng có quyền sản phẩm |
| UC-034 | Xuất, tải sản phẩm và theo dõi bản xuất | Người dùng có quyền sản phẩm |
| UC-035 | Tạo và xem hình minh họa, cảnh video học tập | Người dùng có quyền artifact; provider ảnh/TTS |
| UC-036 | Duyệt ứng viên bộ nhớ trước khi sử dụng | Người dùng sở hữu bộ nhớ |
| UC-037 | Thêm, sửa và dọn dữ kiện bộ nhớ | Chủ bộ nhớ |
| UC-038 | Gợi nhớ và xem đồ thị tri thức cá nhân | Chủ bộ nhớ |
| UC-039 | Quản lý tùy chọn và thuộc tính cá nhân | Người dùng sở hữu hồ sơ |
| UC-040 | Xem thống kê và sức khỏe bộ nhớ | Chủ bộ nhớ |
| UC-041 | Tìm kiếm hợp nhất và xem dòng thời gian | Thành viên workspace |
| UC-042 | Tra cứu metadata học liệu bằng công cụ nội bộ | Thành viên workspace |
| UC-043 | Xem thống kê sử dụng và chi phí AI | Người dùng có quyền thống kê |
| UC-044 | Đánh giá hoặc báo cáo câu trả lời | Thành viên có quyền đọc câu trả lời |
| UC-045 | Nhận thông báo và lời nhắc ôn tập | Người dùng đã đăng nhập |
| UC-046 | Tạo thông báo quản trị | ADMIN |
| UC-047 | Giám sát pattern, hệ thống và xuất dashboard | Người dùng / ADMIN theo dependency từng API |
| UC-048 | Kiểm tra sức khỏe và khả năng phục vụ | Client giám sát; người gọi theo quyền từng probe |
| UC-049 | Nhập câu hỏi bằng giọng nói | Người dùng đã đăng nhập |
| UC-050 | Tạo ảnh bằng công cụ ảnh | Người dùng có cấu hình provider phù hợp |
| UC-051 | Quản trị người dùng và bảo vệ tài khoản quản trị cuối | ADMIN đang hoạt động |
| UC-052 | Quản trị workspace và chuyển chủ sở hữu | ADMIN |
| UC-053 | Kiểm kê OAuth CloudCode legacy | Người gọi route legacy; Google |
| UC-054 | Kiểm kê RAG compatibility chưa hoàn thiện | Người gọi compatibility API |

### 3.8.1. Nhóm danh tính

![Sơ đồ hoặc giao diện minh họa](assets/report_media/05e24b15087f9d5f.png)

Hình 3.2. Ca sử dụng nhóm danh tính

UC-001. Đăng ký tài khoản

Bảng 3.6. UC-001 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách |
| Tiền điều kiện | Chưa có tài khoản phù hợp; dịch vụ xác thực và Redis hoạt động. |
| Kích hoạt | Khách gửi biểu mẫu đăng ký. |
| Luồng chính | 1. Nhập email, mật khẩu và thông tin được schema chấp nhận.<br>2. Máy chủ chuẩn hóa email, kiểm tra dữ liệu và giới hạn tần suất.<br>3. Kiểm tra tài khoản đã tồn tại, băm mật khẩu và tạo người dùng theo service.<br>4. Trả kết quả đăng ký; giao diện chuyển sang bước xác thực hoặc đăng nhập theo kết quả. |
| Thay thế / ngoại lệ | Email trùng hoặc dữ liệu sai: từ chối, không tạo thêm tài khoản.<br>Redis không khả dụng: trả 503 trước khi xử lý credential; vượt giới hạn: 429. |
| Hậu điều kiện | Tài khoản hợp lệ được lưu hoặc không có tài khoản mới khi yêu cầu thất bại. |
| Quy tắc / giới hạn | Mật khẩu mới 8..64 ký tự; không lưu mật khẩu thô.<br>Đăng ký không tự cấp ADMIN hoặc quyền workspace của người khác. |

UC-002. Đăng nhập bằng mật khẩu

Bảng 3.7. UC-002 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách |
| Tiền điều kiện | Có tài khoản đang hoạt động; biết email và mật khẩu. |
| Kích hoạt | Người dùng bấm đăng nhập. |
| Luồng chính | 1. Nhập email và mật khẩu.<br>2. Máy chủ áp dụng rate limit, chuẩn hóa email và xác minh hash mật khẩu.<br>3. Kiểm tra trạng thái tài khoản và tạo phiên refresh gắn với người dùng.<br>4. Cấp access JWT gắn sid và thông tin phiên cho client. |
| Thay thế / ngoại lệ | Sai thông tin: trả lỗi xác thực chung; email không tồn tại vẫn thực hiện dummy hash verification.<br>Tài khoản bị vô hiệu hóa hoặc quá tần suất: từ chối; không cấp phiên. |
| Hậu điều kiện | Có phiên hợp lệ để truy cập API được bảo vệ. |
| Quy tắc / giới hạn | Token hợp lệ chưa đủ: request còn kiểm tra sid và trạng thái user.<br>Không ghi credential vào URL hoặc log. |

UC-003. Xác minh email bằng OTP

Bảng 3.8. UC-003 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách / người dùng |
| Tiền điều kiện | SMTP và Redis được cấu hình; mục đích OTP thuộc tập schema cho phép. |
| Kích hoạt | Yêu cầu gửi hoặc xác minh OTP. |
| Luồng chính | 1. Nhập email và mục đích xác minh.<br>2. Máy chủ lấy lease theo mailbox và gửi mã qua SMTP ngoài event loop.<br>3. Người dùng nhập sáu chữ số ASCII còn hạn.<br>4. Redis kiểm tra email, mục đích, hash mã và số lần thử bằng thao tác nguyên tử. |
| Thay thế / ngoại lệ | Yêu cầu đồng thời hoặc vượt tần suất: 429; không nói rằng mã đã gửi nếu SMTP chưa nhận.<br>SMTP/Redis lỗi: trả lỗi phù hợp; mã sai, hết hạn hoặc đã consume không được dùng. |
| Hậu điều kiện | Có kết quả xác minh gắn đúng mã/email/intent; thao tác nhạy cảm vẫn phải consume mã đúng. |
| Quy tắc / giới hạn | SMTP chấp nhận không chứng minh thư đã vào inbox.<br>Không dùng một cờ verified chung cho mọi intent; mã chỉ consume một lần. |

UC-004. Khôi phục hoặc thay đổi mật khẩu

Bảng 3.9. UC-004 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng / khách quên mật khẩu |
| Tiền điều kiện | Có tài khoản và điều kiện xác minh của từng flow. |
| Kích hoạt | Gửi yêu cầu đặt lại hoặc đổi mật khẩu. |
| Luồng chính | 1. Chọn password_reset bằng email OTP hoặc password_change theo luồng có mật khẩu hiện tại.<br>2. Cung cấp dữ liệu xác minh và mật khẩu mới.<br>3. Máy chủ kiểm tra intent, consume OTP khi được yêu cầu và cập nhật hash mật khẩu.<br>4. Thu hồi toàn bộ refresh session; người dùng đăng nhập lại bằng mật khẩu mới. |
| Thay thế / ngoại lệ | Mật khẩu hiện tại hoặc OTP sai: không thay đổi tài khoản.<br>Mã đã dùng/hết hạn hoặc backend xác minh lỗi: từ chối; không báo thành công giả. |
| Hậu điều kiện | Mật khẩu được cập nhật khi xác minh thành công; phiên cũ không còn hợp lệ. |
| Quy tắc / giới hạn | Áp dụng được flow khôi phục cho tài khoản tạo bằng Google chưa biết mật khẩu nội bộ.<br>Không đưa mã OTP vào log; không bỏ qua intent-bound verification. |

UC-005. Đăng nhập ứng dụng bằng Google

Bảng 3.10. UC-005 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách; Google OAuth |
| Tiền điều kiện | Cấu hình Google OAuth hợp lệ; frontend origin thuộc allowlist. |
| Kích hoạt | Chọn đăng nhập Google. |
| Luồng chính | 1. Frontend tạo browser verifier theo tab và gửi hash cùng origin khi bắt đầu.<br>2. Backend lưu state có hạn vào Redis rồi chuyển tới Google.<br>3. Callback consume state, kiểm Google ID/email đã xác minh và tạo exchange code dùng một lần.<br>4. Frontend gửi exchange code cùng verifier để nhận phiên; xóa query OAuth khỏi URL. |
| Thay thế / ngoại lệ | Thiếu cấu hình: trả về lỗi cấu hình, không tạo state giả.<br>State/code hết hạn, đã dùng, verifier không khớp hoặc email gắn Google ID khác: từ chối ghép tài khoản. |
| Hậu điều kiện | Có phiên ứng dụng cho danh tính được xác minh; có thể liên kết CloudCode nếu Google cấp credential phù hợp. |
| Quy tắc / giới hạn | Application token không nằm trong redirect URL.<br>Không chiếm legacy CloudCode account chỉ vì trùng email; Google consent thật phụ thuộc môi trường. |

UC-006. Làm mới và kết thúc phiên

Bảng 3.11. UC-006 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có refresh token hoặc phiên access còn hiệu lực tương ứng. |
| Kích hoạt | Access hết hạn hoặc người dùng đăng xuất. |
| Luồng chính | 1. Client dùng refresh token để yêu cầu cặp token mới khi cần.<br>2. Backend tra hash và khóa hàng phiên để xoay token an toàn.<br>3. Các request frontend dùng chung một lượt refresh, retry với token mới.<br>4. Khi đăng xuất, thu hồi phiên đã xác thực và xóa credential cục bộ. |
| Thay thế / ngoại lệ | Refresh đã bị thu hồi/hết hạn: yêu cầu đăng nhập lại.<br>Logout mạng lỗi: client vẫn xóa local credential nhưng cảnh báo chưa xác nhận thu hồi phía server. |
| Hậu điều kiện | Phiên được xoay hoặc kết thúc; không sử dụng lại refresh token đã consume. |
| Quy tắc / giới hạn | sid của access JWT phải thuộc user và chưa bị thu hồi.<br>Không đồng nhất xóa token trình duyệt với thu hồi thành công trên server. |

UC-007. Xem hồ sơ và hoạt động tài khoản

Bảng 3.12. UC-007 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có phiên hợp lệ. |
| Kích hoạt | Mở hồ sơ hoặc hoạt động gần đây. |
| Luồng chính | 1. Gọi API hồ sơ hiện tại.<br>2. Máy chủ xác định user từ phiên thay vì ID tùy ý.<br>3. Truy vấn các bản ghi hoạt động còn tồn tại của chính user, giới hạn và sắp theo thời gian.<br>4. Hiển thị hồ sơ và dòng thời gian trả về. |
| Thay thế / ngoại lệ | Phiên không còn hợp lệ: 401.<br>Bản ghi đã xóa hoặc workspace đã mất quyền không xuất hiện đầy đủ trong dòng thời gian. |
| Hậu điều kiện | Người dùng đọc thông tin thuộc phạm vi tài khoản. |
| Quy tắc / giới hạn | Đây không phải audit log bất biến hoặc lịch sử mọi lần đăng nhập.<br>Không dùng recent activity để khẳng định đã truy vết mọi thao tác đã xóa. |

### 3.8.2. Nhóm workspace

![Sơ đồ hoặc giao diện minh họa](assets/report_media/245aebd963403c13.png)

Hình 3.3. Ca sử dụng nhóm workspace

UC-008. Tạo, chọn và xem tổng quan workspace

Bảng 3.13. UC-008 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có phiên hợp lệ. |
| Kích hoạt | Mở danh sách hoặc tạo workspace. |
| Luồng chính | 1. Xem các workspace được phép tham gia.<br>2. Gửi tên và thuộc tính khi tạo mới.<br>3. Máy chủ tạo workspace và membership phù hợp trong giao dịch.<br>4. Chọn workspace để đọc chi tiết, tổng quan và học liệu trong phạm vi membership. |
| Thay thế / ngoại lệ | Dữ liệu không hợp lệ: 422; workspace không tồn tại hoặc không có quyền: từ chối.<br>Thống kê chưa có dữ liệu phải hiển thị tình trạng rỗng, không suy thành lỗi provider. |
| Hậu điều kiện | Có workspace mới hoặc workspace hiện có được chọn. |
| Quy tắc / giới hạn | Không suy quyền truy cập từ việc biết UUID.<br>Tổng quan chịu scope workspace của request. |

UC-009. Quản lý cấu hình và vòng đời workspace

Bảng 3.14. UC-009 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | OWNER; thành viên rời workspace |
| Tiền điều kiện | Membership còn hiệu lực; người đổi cấu hình/xóa là OWNER. |
| Kích hoạt | Sửa, xóa hoặc rời workspace. |
| Luồng chính | 1. Đọc workspace và quyền hiện tại.<br>2. Gửi yêu cầu đổi cấu hình, xóa hoặc rời workspace.<br>3. Backend khóa hàng workspace và kiểm tra lại quyền sau khi chờ khóa.<br>4. Áp dụng thay đổi rồi cập nhật danh sách workspace trên client. |
| Thay thế / ngoại lệ | EDITOR/VIEWER không được đổi cấu hình hoặc xóa workspace.<br>OWNER không được tự rời bằng API này; cần chuyển quyền theo flow quản trị. |
| Hậu điều kiện | Thay đổi được lưu khi quyền hợp lệ; tài nguyên ngoài scope không bị thay đổi. |
| Quy tắc / giới hạn | Global ADMIN và OWNER workspace là hai loại quyền khác nhau.<br>Không tuyên bố signed URL cũ mất hiệu lực ngay sau khi xóa membership. |

UC-010. Quản lý thành viên và vai trò workspace

Bảng 3.15. UC-010 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | OWNER |
| Tiền điều kiện | Đang là OWNER của workspace. |
| Kích hoạt | Mở danh sách thành viên và thêm/sửa/xóa membership. |
| Luồng chính | 1. Đọc danh sách thành viên.<br>2. Nhập email chuẩn hóa hoặc chọn membership cần thay đổi.<br>3. Máy chủ khóa workspace và kiểm tra lại OWNER trước khi ghi.<br>4. Thêm thành viên, đổi vai trò hoặc gỡ membership, rồi trả danh sách cập nhật. |
| Thay thế / ngoại lệ | Thêm đồng thời cùng thành viên: một thành công, yêu cầu trùng trả 409 có kiểm soát.<br>Không có membership: 404; không tự hạ quyền hoặc xóa OWNER qua flow thông thường. |
| Hậu điều kiện | Membership phản ánh thao tác hợp lệ. |
| Quy tắc / giới hạn | Khóa workspace dùng chung với chuyển ownership quản trị.<br>Không khẳng định mọi job đang chạy dừng tức thì sau thu hồi membership. |

### 3.8.3. Nhóm học liệu

![Sơ đồ hoặc giao diện minh họa](assets/report_media/c99dd9c7da769a5f.png)

Hình 3.4. Ca sử dụng nhóm học liệu

UC-011. Tải tệp và xác nhận presigned upload

Bảng 3.16. UC-011 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | OWNER / EDITOR trong workspace |
| Tiền điều kiện | Có quyền ghi học liệu; loại và kích thước tệp được admission chấp nhận. |
| Kích hoạt | Chọn tệp tải trực tiếp hoặc tải qua presigned URL. |
| Luồng chính | 1. Gửi multipart hoặc xin URL ký rồi tải object lên kho.<br>2. Máy chủ kiểm tra workspace, loại tệp, dung lượng và điều kiện chống trùng.<br>3. Với presigned upload, gửi confirm để xác nhận object và tạo version/job theo pipeline chuẩn.<br>4. Worker trích xuất, chia chunk và lập chỉ mục; UI theo dõi trạng thái thay vì coi HTTP upload là READY. |
| Thay thế / ngoại lệ | File trùng được trả lỗi nghiệp vụ dễ đọc; không xuất thô JSON lỗi ra thông báo.<br>Object thiếu/sai metadata hoặc tệp không hỗ trợ: từ chối; job lỗi không được đánh READY giả. |
| Hậu điều kiện | Tệp/version/job hợp lệ được lưu hoặc không tạo kết quả thành công giả. |
| Quy tắc / giới hạn | Video upload trực tiếp bị giới hạn theo admission hiện hành; không suy hỗ trợ từ phần mở rộng.<br>Không công bố đầy đủ embedding/index khi mới nhận upload; số embedding phải khớp chunk. |

UC-012. Nhập học liệu từ URL

Bảng 3.17. UC-012 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | OWNER / EDITOR |
| Tiền điều kiện | Có quyền ghi workspace; URL hợp lệ theo policy. |
| Kích hoạt | Dán URL vào chức năng nhập học liệu. |
| Luồng chính | 1. Gửi URL cùng workspace và thông tin nguồn.<br>2. Máy chủ kiểm tra scheme/host/IP và điều kiện SSRF, kể cả redirect.<br>3. Tải hoặc trích nội dung qua đường xử lý được hỗ trợ.<br>4. Tạo học liệu và job lập chỉ mục, trả trạng thái để theo dõi. |
| Thay thế / ngoại lệ | URL mạng nội bộ, đích không an toàn hoặc redirect không hợp lệ: từ chối.<br>Nguồn không tải được, transcript không có hoặc định dạng không hỗ trợ: báo lỗi có kiểm soát. |
| Hậu điều kiện | Học liệu từ URL được đưa vào pipeline được phép. |
| Quy tắc / giới hạn | Nguồn YouTube dựa vào transcript không đồng nghĩa đã xử lý toàn bộ khung hình video.<br>Không coi URL nhập được là bằng chứng đã có mọi modality. |

UC-013. Duyệt kho, đọc và tải học liệu

Bảng 3.18. UC-013 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên workspace |
| Tiền điều kiện | Còn membership và quyền đọc tài liệu. |
| Kích hoạt | Mở kho hoặc chọn một tài liệu. |
| Luồng chính | 1. Liệt kê và lọc học liệu trong workspace.<br>2. Chọn tài liệu để lấy metadata, phiên bản và khả năng chỉ mục.<br>3. Đọc nội dung/chunk hoặc mở tệp theo kiểu dữ liệu; bảng tính giữ cấu trúc hàng/cột ở UI.<br>4. Tải tệp gốc nếu người dùng yêu cầu và còn quyền. |
| Thay thế / ngoại lệ | Tài liệu chưa sẵn sàng: hiển thị trạng thái, không giả có nội dung.<br>Tài liệu mất quyền, đã xóa hoặc object không tồn tại: trả lỗi thay vì lộ nội dung ngoài workspace. |
| Hậu điều kiện | Người dùng đọc hoặc tải nguồn được phép; không sửa học liệu. |
| Quy tắc / giới hạn | Chunk metadata/capabilities phản ánh dữ liệu thực đã xử lý.<br>GET nội dung không tự chứng minh native visual retrieval đã thành công. |

UC-014. Lưu trữ, khôi phục và xóa học liệu

Bảng 3.19. UC-014 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người có quyền ghi học liệu |
| Tiền điều kiện | Học liệu thuộc workspace được phép quản lý. |
| Kích hoạt | Chọn archive, restore hoặc delete. |
| Luồng chính | 1. Xác định học liệu và trạng thái hiện tại.<br>2. Gửi thao tác vòng đời phù hợp.<br>3. Backend kiểm tra quyền và thực hiện thay đổi cùng xử lý dữ liệu liên quan theo service.<br>4. Client làm mới danh sách, bộ lọc và lựa chọn nguồn Chat/Study. |
| Thay thế / ngoại lệ | Không có quyền hoặc học liệu không tồn tại: từ chối.<br>Dữ liệu index/kho object phụ thuộc tác vụ dọn của hệ thống; lỗi phải được báo, không tự kết luận đã xóa mọi bản sao. |
| Hậu điều kiện | Trạng thái học liệu thay đổi theo kết quả giao dịch. |
| Quy tắc / giới hạn | Archive khác xóa vĩnh viễn.<br>Không dùng tài liệu đã bị loại khỏi scope để tạo citation mới. |

UC-015. Lập chỉ mục lại và làm giàu đa phương thức

Bảng 3.20. UC-015 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người có quyền ghi; worker xử lý |
| Tiền điều kiện | Tệp/version hợp lệ và tồn tại; dịch vụ xử lý cần thiết hoạt động. |
| Kích hoạt | Yêu cầu reindex hoặc retry enrichment. |
| Luồng chính | 1. Người dùng gửi yêu cầu theo document/version hiện hành.<br>2. Service kiểm tra quyền, trạng thái và chống xử lý trùng rồi xếp job.<br>3. Worker tạo chunk/embedding và dữ liệu bảng/ảnh/provenance theo loại nguồn.<br>4. Chỉ công bố index/enrichment khi qua điều kiện nhất quán; lưu lỗi khi không đạt. |
| Thay thế / ngoại lệ | Thiếu embedding, parser lỗi hoặc dữ liệu rỗng: fail-closed thay vì READY sai.<br>Graph/model phụ trợ không khả dụng: thể hiện degraded/pending/failed theo capability, không coi là đủ mọi modality. |
| Hậu điều kiện | Index/capability mới được công bố khi hợp lệ; job lỗi có thông tin để thử lại. |
| Quy tắc / giới hạn | OCR, embedding, rerank là tool/service, không phải bốn Agent độc lập.<br>Native modality và text extraction là các đường khác nhau; không bảo đảm mọi câu hỏi đều chọn đúng modality. |

UC-016. Tổ chức danh mục học liệu

Bảng 3.21. UC-016 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên có quyền tương ứng |
| Tiền điều kiện | Có workspace và quyền đọc/ghi theo thao tác. |
| Kích hoạt | Mở hoặc chỉnh danh mục. |
| Luồng chính | 1. Liệt kê các danh mục.<br>2. Tạo/sửa/xóa danh mục hoặc gán tài liệu vào danh mục.<br>3. Nếu chọn phân loại/tóm tắt AI, máy chủ dùng nguồn và provider theo cấu hình.<br>4. Lưu kết quả và làm mới danh mục/tài liệu liên quan. |
| Thay thế / ngoại lệ | Danh mục/tài liệu khác workspace hoặc không có quyền: từ chối.<br>AI thất bại: báo lỗi của thao tác, không nhận là đã phân loại/tóm tắt thành công. |
| Hậu điều kiện | Cấu trúc phân loại được cập nhật trong scope. |
| Quy tắc / giới hạn | Danh mục không thay thế ACL của tài liệu.<br>Lỗi provider không được biến thành số liệu thống kê giả. |

### 3.8.4. Nhóm chat

![Sơ đồ hoặc giao diện minh họa](assets/report_media/cc87cb545bcdb794.png)

Hình 3.5. Ca sử dụng nhóm chat

UC-017. Quản lý hội thoại và ghi chú

Bảng 3.22. UC-017 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên workspace |
| Tiền điều kiện | Có membership workspace. |
| Kích hoạt | Mở danh sách hoặc thực hiện thao tác hội thoại. |
| Luồng chính | 1. Tạo hội thoại hoặc đọc danh sách phân trang.<br>2. Mở chi tiết, lịch sử, thống kê hoặc ảnh workspace.<br>3. Đổi tiêu đề, ghi chú, ghim/lưu trữ theo nhu cầu.<br>4. Xóa một/nhiều hội thoại rồi revalidate danh sách đang hoạt động và lưu trữ. |
| Thay thế / ngoại lệ | Bulk delete chỉ nhận tối đa số lượng schema cho phép; kiểm ACL toàn bộ yêu cầu.<br>Hội thoại không tồn tại hoặc mất quyền: từ chối; danh sách không được cộng trùng qua các trang. |
| Hậu điều kiện | Metadata và danh sách hội thoại đồng bộ với server. |
| Quy tắc / giới hạn | Server trả total thực; UI không coi trang đầu là toàn bộ dữ liệu.<br>Xóa nhiều hội thoại không được bỏ kiểm workspace của từng ID. |

UC-018. Hỏi đáp và theo dõi câu trả lời Chat

Ở Chat hiện hành, execution_mode, capability route và workflow P0–P3 là ba lớp phân tuyến khác nhau. document_ids=[] được chuẩn hóa về None tại entry Chat; muốn giới hạn nguồn phải truyền các ID cụ thể. Agent/nhóm còn chốt nguồn và quyền theo snapshot cấu hình, không được suy [] luôn vô hiệu hóa truy hồi.

Bảng 3.23. UC-018 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên workspace; provider AI |
| Tiền điều kiện | Có hội thoại, nguồn và model hợp lệ; còn quyền workspace. |
| Kích hoạt | Gửi câu hỏi bằng giao diện streaming hoặc buffered. |
| Luồng chính | 1. Client gửi câu hỏi, conversation, nguồn chọn và model; một luồng Chat kết hợp.<br>2. Backend kiểm quyền, rate limit, lock hội thoại/dedup, guardrails và PII.<br>3. Router chọn đường trả lời phù hợp: xã giao/công cụ, RAG, AI trực tiếp, ảnh hoặc Agent.<br>4. Stream token/citation/metadata và các thay thế hợp lệ; lưu message rồi phát SAVED/DONE.<br>5. Client đồng bộ lại message theo ID đã lưu và trạng thái terminal thực. |
| Thay thế / ngoại lệ | Guardrail bị chặn hoặc checker lỗi fail-closed: không gọi downstream AI bằng query gốc.<br>Provider lỗi trước token có thể fallback theo policy; sau token không âm thầm đổi model.<br>SSE lỗi sau HTTP 200 phải đọc event lỗi; DONE không tự có nghĩa Agent accepted. |
| Hậu điều kiện | Có câu trả lời được lưu đúng hoặc lỗi có kiểm soát; không thêm hai USER bubble cho một request trùng. |
| Quy tắc / giới hạn | Chat thống nhất giữ source scope, claim về học liệu cần nguồn; không giả citation khi thiếu bằng chứng.<br>Không còn selector mode nguồn; recent history/summary và approved memory giữ ngữ cảnh, tạo ảnh cần bật cờ.<br>Hybrid được phối hợp AI và nguồn; không bịa citation hoặc gán thiếu bằng chứng thành kết luận chắc chắn. |

UC-019. Sửa câu hỏi và thay thế nhánh hội thoại

Bảng 3.24. UC-019 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền sửa tin nhắn USER |
| Tiền điều kiện | Có tin nhắn USER đích và nhánh hội thoại còn nguyên tại lúc bắt đầu. |
| Kích hoạt | Sửa hoặc xử lý lại câu hỏi trước đó. |
| Luồng chính | 1. Server kiểm quyền, lấy lock hội thoại dùng chung với Send và ghi nhận nhánh hiện hành.<br>2. Sinh câu trả lời với lịch sử trước tin nhắn đích, không lấy summary/memory từ tương lai cũ.<br>3. Stage kết quả và các side effect học tập; giữ SAVED cho tới trạng thái terminal thành công.<br>4. Trong giao dịch cuối, kiểm tra nhánh, cập nhật USER, thay nhánh cũ và commit kết quả; sau commit mới dispatch Study đã stage. |
| Thay thế / ngoại lệ | ERROR, FAILED, disconnect hoặc branch conflict: rollback, giữ nhánh cũ; không publish Study job đã stage.<br>Edit/Send đồng thời phải chịu cơ chế serialization/conflict; không ghép assistant của hai nhánh. |
| Hậu điều kiện | Nhánh thay thế nguyên tử khi thành công; khi lỗi nội dung và nhánh cũ còn nguyên. |
| Quy tắc / giới hạn | Không coi mọi DONE là thành công; kiểm terminal Agent.<br>Không commit assistant riêng ở cache/guardrail/sanitizer trong edit; không có artifact chạy mồ côi từ edit lỗi. |

UC-020. Kiểm tra trích dẫn và tìm lịch sử trò chuyện

Bảng 3.25. UC-020 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên workspace |
| Tiền điều kiện | Có quyền đọc tin nhắn/nguồn tương ứng. |
| Kích hoạt | Bấm citation hoặc tìm tin nhắn. |
| Luồng chính | 1. Tìm từ khóa trong phạm vi workspace hoặc chọn marker nguồn.<br>2. Lấy danh sách citation thật của message.<br>3. UI ánh xạ marker theo định danh chunk và thứ tự hiển thị; mở nguồn/provenance tương ứng.<br>4. Người dùng đối chiếu nội dung đã trả lời với đoạn trích. |
| Thay thế / ngoại lệ | Chunk không tồn tại hoặc không được phép: không tạo source giả.<br>Nguồn không được final answer trích có thể bị gỡ sau correction; UI phải cập nhật chứ không giữ nguồn cũ thừa. |
| Hậu điều kiện | Truy xuất được nguồn thật trong scope hoặc thông báo giới hạn. |
| Quy tắc / giới hạn | DB provenance của metadata tool không giả thành numbered Chunk citation.<br>Có citation không tự chứng minh mọi claim semantic đều đúng. |

### 3.8.5. Nhóm agent

![Sơ đồ hoặc giao diện minh họa](assets/report_media/f367ead5355f14d9.png)

Hình 3.6. Ca sử dụng nhóm agent

UC-021. Theo dõi tiến trình và kiểm chứng đa tác tử

Đặc tả này bao quát trace của workflow có kiểm chứng. Agent riêng và Agent Team độc lập có actor loop, task/attempt và cơ chế chờ riêng tại UC-055–UC-064; bốn vai trò workflow không phải bốn thành viên nhóm cố định.

Bảng 3.26. UC-021 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Chủ Agent Run còn membership |
| Tiền điều kiện | Có Agent Run thuộc người dùng và workspace còn truy cập được. |
| Kích hoạt | Mở trace hoặc tải lại tiến trình. |
| Luồng chính | 1. Lấy trạng thái run cùng plan, budget và provenance.<br>2. Đọc steps và events sau sequence đã nhận để dựng tiến trình không trùng.<br>3. Đọc verification/decision và recommendation đã được phép công bố.<br>4. UI hiển thị từng bước có ý nghĩa, phân biệt completed/refused/failed và kết quả đã lưu. |
| Thay thế / ngoại lệ | User khác cùng workspace biết run ID vẫn không được đọc dữ liệu học tập cá nhân.<br>Chưa đủ bằng chứng: trả phần có căn cứ cùng giới hạn theo policy; lỗi thực thi không được giả là controlled refusal. |
| Hậu điều kiện | Trace được dựng từ dữ liệu persisted trong scope. |
| Quy tắc / giới hạn | Coordinator, Evidence, Learning Decision có điều kiện và Critic chạy theo budget, không lưu chain-of-thought.<br>Durable recovery dùng lease/checkpoint và ngân sách; không tự suy exactly-once mọi API bên ngoài.<br>Điểm quyết định là heuristic, không phải xác suất thành công đã hiệu chuẩn. |

UC-022. Phê duyệt hành động học tập do Agent đề xuất

HumanApproval của quyết định học sau khi workflow hoàn tất khác với yêu cầu chờ duyệt trong actor loop. Đường chờ, ràng buộc payload và tiếp tục actor được đặc tả ở UC-063–UC-064.

Bảng 3.27. UC-022 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Chủ yêu cầu phê duyệt |
| Tiền điều kiện | Có approval pending hợp lệ, recommendation đã qua gate và membership còn hiệu lực. |
| Kích hoạt | Chấp thuận hoặc từ chối đề xuất. |
| Luồng chính | 1. Người dùng đọc action, lý do, nguồn và lựa chọn thay thế.<br>2. Gửi quyết định với ID approval.<br>3. Backend khóa/kiểm owner, membership và trạng thái; chống resolve lặp.<br>4. Ghi quyết định và thực hiện/xếp tác vụ được cho phép nếu được chấp thuận. |
| Thay thế / ngoại lệ | Approval đã resolve: xử lý idempotent/conflict theo hợp đồng; không tạo nhiều tác vụ.<br>Từ chối hoặc mất membership: không chạy hành động; chưa đủ bằng chứng không được publish approval như accepted. |
| Hậu điều kiện | Approval có quyết định terminal và side effect được giới hạn. |
| Quy tắc / giới hạn | Không lưu kế hoạch dài hạn trước phê duyệt khi policy/manual yêu cầu.<br>ADMIN không mặc định bỏ owner ACL của dữ liệu học tập cá nhân. |

### 3.8.6. Nhóm ai và kết nối

![Sơ đồ hoặc giao diện minh họa](assets/report_media/a82b87feb1d9dcb5.png)

Hình 3.7. Ca sử dụng nhóm ai và kết nối

UC-023. Khám phá model và chọn Auto hoặc thủ công

Bảng 3.28. UC-023 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có cấu hình nguồn AI hoặc muốn xem catalog. |
| Kích hoạt | Mở bộ chọn model hoặc chọn Auto. |
| Luồng chính | 1. Lấy catalog và lọc theo provider/tính năng/trạng thái.<br>2. Đọc model ID thực, source và trạng thái xác minh/quota được biết.<br>3. Khi Auto, hệ thống phân tích task/độ khó, lọc điều kiện và chọn ứng viên theo routing hiện hành.<br>4. Khi thủ công, gọi đúng model đã ánh xạ theo policy của workflow. |
| Thay thế / ngoại lệ | Key hợp lệ hoặc quota còn không tự bảo đảm quyền gọi từng model.<br>Chưa xác minh không được ghi Sẵn sàng như một lượt gọi đã thành công; model hết quota/không hỗ trợ bị loại theo policy. |
| Hậu điều kiện | Người dùng có lựa chọn model rõ nguồn và trạng thái; Auto có lý do routing. |
| Quy tắc / giới hạn | Không hiển thị heuristic Fit như benchmark chất lượng đã kiểm chứng.<br>Scoring CloudCode không đồng nghĩa đã xếp hạng động toàn bộ provider.<br>Không đổi model sau khi đã stream nội dung; Chat thủ công không tự chuyển model khác. |

UC-024. Cấu hình và kiểm tra API key cá nhân

Bảng 3.29. UC-024 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có credential provider phù hợp. |
| Kích hoạt | Thêm, cập nhật, kiểm tra hoặc xóa API key. |
| Luồng chính | 1. Đọc danh sách nguồn đã cấu hình với bí mật được che.<br>2. Gửi credential mới hoặc yêu cầu xóa theo provider.<br>3. Service lưu credential theo user, làm mất hiệu lực cache cấu hình liên quan.<br>4. Kiểm tra provider rồi client revalidate key/model/status và thống kê liên quan. |
| Thay thế / ngoại lệ | Sai key/thiếu cấu hình: báo trạng thái không dùng được.<br>403, 429, billing hoặc model không hỗ trợ phải phân loại đúng; không biến mọi lỗi thành invalid key. |
| Hậu điều kiện | Nguồn cấu hình được cập nhật và UI phản ánh dữ liệu server. |
| Quy tắc / giới hạn | Không đưa full key vào response/log/docs.<br>Kiểm tra key/catalog không thay thế live inference của từng model; không suy quota 100% khi không có dữ liệu. |

UC-025. Liên kết tài khoản CloudCode qua OAuth

Bảng 3.30. UC-025 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng; Google OAuth |
| Tiền điều kiện | Có phiên ứng dụng và cấu hình OAuth hợp lệ. |
| Kích hoạt | Chọn thêm tài khoản CloudCode qua Google. |
| Luồng chính | 1. Khởi tạo phiên OAuth hoặc lấy URL có state theo flow được hỗ trợ.<br>2. Người dùng đăng nhập/đồng ý trên Google; callback được xử lý bởi backend.<br>3. Backend xác minh danh tính và liên kết credential với quyền truy cập đúng chủ thể.<br>4. Client poll trạng thái, hoàn tất liên kết rồi làm mới danh sách account/model/quota; cho phép hủy phiên chờ. |
| Thay thế / ngoại lệ | Người dùng hủy, state hết hạn hoặc thiếu cấu hình: không tạo account thành công giả.<br>Trùng email không đủ quyền chiếm credential; quyền chia sẻ phải theo danh tính/grant hợp lệ. |
| Hậu điều kiện | Tài khoản được liên kết đúng chủ thể khi OAuth hoàn tất. |
| Quy tắc / giới hạn | Đây là /cloudcode/oauth/*, khác legacy /oauth/*.<br>Đăng nhập bằng Google chủ account có thể nhận quyền theo danh tính đã xác minh, không chỉ theo địa chỉ email tự khai. |

UC-026. Quản lý tài khoản và quyền chia sẻ CloudCode

Bảng 3.31. UC-026 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền trên account |
| Tiền điều kiện | Có tài khoản CloudCode hoặc credential được phép nạp. |
| Kích hoạt | Thêm, làm mới, đặt mặc định, gỡ hoặc thu hồi chia sẻ. |
| Luồng chính | 1. Xem các tài khoản và chi tiết thuộc phạm vi được phép.<br>2. Thêm cấu hình/refresh token qua flow hỗ trợ hoặc cập nhật account hiện có.<br>3. Làm mới một/nhiều account, nạp lại manager và đọc model/quota/statistics.<br>4. Đặt mặc định, gỡ liên kết hoặc thu hồi chia sẻ rồi revalidate UI và routing cache. |
| Thay thế / ngoại lệ | Credential hỏng/không có quyền/nguồn từ chối: ghi trạng thái đúng, không cho user khác ghi đè.<br>Hết quota tạm thời khác account bị cấm; không tự xóa account vì một lỗi transient. |
| Hậu điều kiện | Danh sách account, grants và cấu hình routing phản ánh thao tác hợp lệ. |
| Quy tắc / giới hạn | Quota là hạn mức nguồn cung cấp, không phải điểm chất lượng model.<br>Không lộ refresh/access token cho người không có quyền. |

UC-027. Quản lý trạng thái provider và sinh nội dung trực tiếp

Bảng 3.32. UC-027 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền tương ứng |
| Tiền điều kiện | Có credential/account phù hợp; API được bảo vệ theo dependency. |
| Kích hoạt | Xem provider hoặc gửi yêu cầu sinh nội dung trực tiếp. |
| Luồng chính | 1. Đọc thống kê provider và danh sách account trong scope.<br>2. Bật/tắt account được phép quản lý hoặc xem catalog CloudCode.<br>3. Gửi generate request với model và tham số hợp lệ nếu cần kiểm tra/gọi trực tiếp.<br>4. Manager áp dụng chọn account, deadline, cooldown/fallback và ghi telemetry theo policy. |
| Thay thế / ngoại lệ | 403 subscription: loại cặp account/model không có quyền; 429: backoff theo quota/cooldown.<br>Không có provider đủ điều kiện: trả lỗi, không gắn kết quả của model khác như model đã chọn. |
| Hậu điều kiện | Có phản hồi hoặc lỗi được phân loại; trạng thái account cập nhật theo thao tác. |
| Quy tắc / giới hạn | Gọi trực tiếp generate không đồng nghĩa đã chạy Chat RAG/Agent hoặc lưu conversation.<br>Lọc quyền/quota trước gọi; retry phải bị chặn bởi ngân sách. |

### 3.8.7. Nhóm study

![Sơ đồ hoặc giao diện minh họa](assets/report_media/a996b34a22622bfa.png)

Hình 3.8. Ca sử dụng nhóm study

UC-028. Tạo tác vụ chuyển đổi học liệu bằng AI

Bảng 3.33. UC-028 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên có quyền tạo Study |
| Tiền điều kiện | Có nguồn được phép đọc hoặc đầu vào hợp lệ cho loại tác vụ; provider sẵn sàng. |
| Kích hoạt | Chọn loại chuyển đổi và bấm tạo. |
| Luồng chính | 1. Chọn tài liệu/đầu vào, ngôn ngữ, model và tùy chọn theo loại tác vụ.<br>2. Service kiểm tra scope, nội dung đọc được, quota/capacity và idempotency.<br>3. Snapshot nguồn và cấu hình rồi tạo durable run/job và dispatch worker theo ranh giới giao dịch.<br>4. Worker sinh nội dung, review source/output và lưu kết quả; UI theo dõi run tới terminal. |
| Thay thế / ngoại lệ | So sánh cần đủ nguồn đọc được theo policy; không tự thay chọn nguồn rỗng thành toàn bộ kho ngoài ý muốn.<br>Provider lỗi, schema sai hoặc source review không đạt: run lỗi có thể retry; không lưu sản phẩm thành công giả. |
| Hậu điều kiện | Có tác vụ bền vững và kết quả khi worker hoàn tất, không phải khi HTTP vừa chấp nhận. |
| Quy tắc / giới hạn | Hỗ trợ các action đã khai báo trong Study schema; không suy mọi action đều là call LLM độc lập.<br>Auto được truyền theo workflow; fallback model thủ công Study chỉ trong những trường hợp policy cho phép. |

UC-029. Theo dõi, hủy, thử lại và xóa tác vụ

Bảng 3.34. UC-029 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Chủ tác vụ / người có quyền theo service |
| Tiền điều kiện | Tác vụ thuộc phạm vi truy cập. |
| Kích hoạt | Mở danh sách tác vụ hoặc chọn thao tác. |
| Luồng chính | 1. Liệt kê và đọc run để theo dõi tiến độ/kết quả.<br>2. Nếu chưa terminal, gửi yêu cầu hủy theo trạng thái cho phép.<br>3. Nếu thất bại và có thể retry, tạo lượt xử lý lại qua cơ chế chống trùng.<br>4. Xóa tác vụ theo policy và làm mới danh sách. |
| Thay thế / ngoại lệ | Không có quyền/không tồn tại: từ chối.<br>Hủy không được giả là đã dừng tức thì mọi HTTP provider đã gửi; worker kiểm cancel theo điểm kiểm. |
| Hậu điều kiện | Run có trạng thái nhất quán; retry không nhân đôi tác vụ ngoài ý muốn. |
| Quy tắc / giới hạn | Terminal failed/cancelled khác completed.<br>Danh sách UI poll/revalidate theo trạng thái, không giữ forever spinner khi terminal. |

UC-030. Quản lý thư viện sản phẩm học tập

Bảng 3.35. UC-030 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên có quyền tương ứng |
| Tiền điều kiện | Có quyền workspace/sản phẩm. |
| Kích hoạt | Mở, tạo thủ công hoặc xóa sản phẩm học tập. |
| Luồng chính | 1. Đọc danh sách và tóm tắt artifact.<br>2. Chọn artifact để đọc nội dung hoặc nhập nội dung thủ công hợp lệ.<br>3. Máy chủ kiểm schema, quyền và lưu artifact.<br>4. Xóa một hoặc nhiều kết quả rồi làm mới thư viện. |
| Thay thế / ngoại lệ | Schema sai/ID ngoài scope: từ chối, không sửa artifact người khác.<br>Bulk delete có mục không được phép phải tuân thủ kiểm quyền của service, không bỏ qua ACL. |
| Hậu điều kiện | Thư viện hiển thị các sản phẩm được phép và thay đổi đã lưu. |
| Quy tắc / giới hạn | Tạo thủ công không được gắn là đã qua AI source verification nếu chưa chạy review.<br>Nội dung lịch sử không tự bị viết lại theo prompt mới. |

UC-031. Tạo, làm và chấm Quiz

Bảng 3.36. UC-031 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người học có quyền bộ câu hỏi |
| Tiền điều kiện | Có bộ quiz hợp lệ hoặc dữ liệu tạo quiz thủ công. |
| Kích hoạt | Mở quiz và nộp câu trả lời. |
| Luồng chính | 1. Tạo/liệt kê/chọn bộ câu hỏi trong scope.<br>2. Người học trả lời theo thứ tự câu hỏi.<br>3. Gửi ordered answers và khóa idempotency theo contract.<br>4. Server chấm từ đáp án thật, lưu lượt làm và observation có nguồn, trả kết quả.<br>5. Người có quyền có thể xóa bộ quiz theo policy. |
| Thay thế / ngoại lệ | Câu bỏ trống/null nhận điểm theo quy tắc server, không tin điểm client.<br>Cùng idempotency key nhưng câu trả lời thay đổi: 422; request lặp đúng không tạo nhiều lượt. |
| Hậu điều kiện | Kết quả được chấm phía server và lưu đúng một lượt hợp lệ. |
| Quy tắc / giới hạn | Không phải hệ thống coi thi chống gian lận.<br>Learner decision dùng observation có nguồn và ngưỡng tin cậy; một quiz không đủ kết luận mọi điểm yếu. |

UC-032. Học và ôn thẻ ghi nhớ

Bảng 3.37. UC-032 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người học có quyền bộ thẻ |
| Tiền điều kiện | Có flashcard hợp lệ trong scope. |
| Kích hoạt | Mở bộ thẻ hoặc cập nhật mức nhớ. |
| Luồng chính | 1. Tạo/liệt kê/đọc bộ thẻ.<br>2. Người học xem câu hỏi/đáp án và tự đánh giá theo lựa chọn hỗ trợ.<br>3. Gửi trạng thái ôn tập; server cập nhật tiến độ và lịch theo logic hiện hành.<br>4. Có thể reset tiến độ hoặc xóa bộ thẻ theo quyền. |
| Thay thế / ngoại lệ | ID thẻ/bộ không hợp lệ hoặc không có quyền: từ chối.<br>Request cập nhật lặp không được biến thành nhiều observation ngoài policy idempotency. |
| Hậu điều kiện | Tiến độ ôn tập được lưu cho đúng phạm vi người học. |
| Quy tắc / giới hạn | Tự đánh giá flashcard không tương đương kiểm tra kiến thức khách quan.<br>Reset khác xóa dữ liệu bộ thẻ. |

UC-033. Chỉnh sửa AI, theo dõi tiến độ và lưu sổ tay

Bảng 3.38. UC-033 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền sản phẩm |
| Tiền điều kiện | Có nội dung/sản phẩm học tập trong scope. |
| Kích hoạt | Yêu cầu sửa nội dung, cập nhật học hoặc lưu sổ tay. |
| Luồng chính | 1. Chọn đoạn nội dung và yêu cầu chỉnh sửa hoặc cập nhật tiến độ.<br>2. Backend kiểm quyền, kiểu sản phẩm và tham số.<br>3. Với AI edit, gọi provider theo cấu hình và kiểm tra kết quả trước khi trả.<br>4. Lưu tiến độ hoặc đầu ra vào notebook theo API riêng và phản ánh trạng thái. |
| Thay thế / ngoại lệ | AI lỗi: không báo đã lưu nội dung chỉnh sửa.<br>Notebook/nguồn không thuộc workspace: từ chối; không dùng thao tác save để vượt ACL. |
| Hậu điều kiện | Thay đổi tiến độ/sổ tay được lưu hoặc kết quả chỉnh sửa được trả rõ. |
| Quy tắc / giới hạn | Kết quả AI chỉnh sửa không tự trở thành sự thật đã kiểm chứng.<br>Người dùng vẫn cần xem lại nội dung trước sử dụng. |

UC-034. Xuất, tải sản phẩm và theo dõi bản xuất

Bảng 3.39. UC-034 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền sản phẩm |
| Tiền điều kiện | Sản phẩm tồn tại, đủ điều kiện xuất định dạng yêu cầu. |
| Kích hoạt | Chọn tải xuống hoặc chuẩn bị export. |
| Luồng chính | 1. Gửi yêu cầu download trực tiếp hoặc prepare export.<br>2. Backend kiểm quyền, định dạng và phiên bản nội dung.<br>3. Tạo bản xuất hoặc xếp job; client hỏi trạng thái khi chưa sẵn sàng.<br>4. Khi thành công, tải tệp thực và trình bày tên/định dạng đúng. |
| Thay thế / ngoại lệ | Nội dung chưa hợp lệ, job lỗi hoặc tệp chưa sẵn sàng: không trả đường tải giả.<br>Preview không được coi là MP4 hoàn chỉnh; file hỏng phải báo lỗi. |
| Hậu điều kiện | Người dùng nhận tệp được phép hoặc trạng thái lỗi rõ ràng. |
| Quy tắc / giới hạn | Thời lượng video phải đo từ MP4 thực, không suy từ tổng duration đề xuất.<br>Không tuyên bố nghiệm thu chất lượng hình/âm chỉ từ trạng thái export completed. |

UC-035. Tạo và xem hình minh họa, cảnh video học tập

Bảng 3.40. UC-035 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền artifact; provider ảnh/TTS |
| Tiền điều kiện | Có artifact và nội dung nguồn hợp lệ cho media. |
| Kích hoạt | Yêu cầu tạo visual hoặc shot. |
| Luồng chính | 1. Lấy nội dung và cấu hình cảnh từ artifact được phép.<br>2. Tạo prompt/storyboard phù hợp nội dung và gọi model ảnh theo policy.<br>3. Kiểm tra ảnh/nội dung, ghép chữ/công thức có kiểm soát theo pipeline visual.<br>4. Lưu media/provenance rồi trả trạng thái hoặc media cho client xem. |
| Thay thế / ngoại lệ | Ảnh AI sai chữ/công thức, OCR gate không đạt: sửa/thử lại có giới hạn hoặc báo lỗi, không bỏ gate để coi thành công.<br>Provider hết quota hoặc thiếu ffmpeg/TTS ở môi trường chạy: báo lỗi đúng thành phần. |
| Hậu điều kiện | Có media được tạo và kiểm tra theo gate hiện hành hoặc lỗi có thể truy vết. |
| Quy tắc / giới hạn | Ảnh minh họa không phải nguồn factual mới.<br>Không bảo đảm đẹp hoặc semantic đúng hoàn toàn chỉ vì đã qua kiểm cấu trúc/OCR.<br>Kết quả ảnh/cảnh khác bản video xuất cuối. |

### 3.8.8. Nhóm bộ nhớ

![Sơ đồ hoặc giao diện minh họa](assets/report_media/0c93cb749e454cc3.png)

Hình 3.9. Ca sử dụng nhóm bộ nhớ

UC-036. Duyệt ứng viên bộ nhớ trước khi sử dụng

Bảng 3.41. UC-036 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng sở hữu bộ nhớ |
| Tiền điều kiện | Có ứng viên được extraction tạo ở trạng thái pending. |
| Kích hoạt | Mở màn hình duyệt bộ nhớ. |
| Luồng chính | 1. Liệt kê pending facts thuộc user/workspace.<br>2. Người dùng đọc dữ kiện và nguồn/ngữ cảnh có sẵn.<br>3. Chấp thuận hoặc từ chối từng ứng viên.<br>4. Khi chấp thuận, lưu fact được dùng và xếp enrichment thích hợp; làm mất hiệu lực cache liên quan. |
| Thay thế / ngoại lệ | Ứng viên của user khác hoặc đã xử lý không được duyệt lại để nhân đôi dữ liệu.<br>Extraction lỗi không được tự bỏ qua bước duyệt. |
| Hậu điều kiện | Chỉ dữ kiện được chấp thuận mới đi vào đường recall/graph sử dụng. |
| Quy tắc / giới hạn | Pending facts không phải memory đã được xác nhận.<br>Cá nhân trong conversation dùng chung vẫn tách theo sender, không theo người tạo conversation. |

UC-037. Thêm, sửa và dọn dữ kiện bộ nhớ

Bảng 3.42. UC-037 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Chủ bộ nhớ |
| Tiền điều kiện | Còn quyền workspace và sở hữu dữ kiện. |
| Kích hoạt | Tạo/sửa/xóa hoặc điều chỉnh dữ kiện. |
| Luồng chính | 1. Liệt kê các fact trong scope.<br>2. Thêm chủ động hoặc sửa nội dung/importance, ghim dữ kiện.<br>3. Service kiểm owner, cập nhật DB và phần enrichment/cache tương ứng.<br>4. Xóa một/nhiều fact hoặc dọn theo điều kiện rồi revalidate danh sách. |
| Thay thế / ngoại lệ | ID ngoài owner/workspace: từ chối.<br>Enrichment lỗi phải thể hiện đúng trạng thái; dữ kiện xóa không được hồi sinh từ cache stale. |
| Hậu điều kiện | Dữ kiện và cache trong scope được cập nhật theo thao tác. |
| Quy tắc / giới hạn | Memory cá nhân không chia sẻ mặc định cho mọi thành viên workspace.<br>Không chỉ invalidate conversation do user tạo mà bỏ conversation dùng chung user đã chat. |

UC-038. Gợi nhớ và xem đồ thị tri thức cá nhân

Bảng 3.43. UC-038 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Chủ bộ nhớ |
| Tiền điều kiện | Có workspace còn quyền; dữ kiện đã được dùng theo policy. |
| Kích hoạt | Tìm dữ kiện hoặc mở knowledge graph. |
| Luồng chính | 1. Gửi query recall hoặc yêu cầu graph trong scope.<br>2. Service lấy fact/quan hệ được phép và áp dụng bộ lọc.<br>3. Trả dữ kiện kèm metadata/provenance sẵn có.<br>4. Người dùng xem hoặc thêm triples chủ động theo schema hỗ trợ. |
| Thay thế / ngoại lệ | Không có dữ kiện phù hợp: trả rỗng, không suy ra một sự kiện cá nhân.<br>Graph lỗi không được đổi sang dữ liệu workspace của user khác. |
| Hậu điều kiện | Có context/đồ thị được phép, không tạo kết luận cá nhân từ dữ liệu ngoài scope. |
| Quy tắc / giới hạn | Memory không được giả làm citation học liệu; giữ provenance và scope người gửi.<br>Chat thống nhất recall Memori đã duyệt theo scope user/workspace. |

UC-039. Quản lý tùy chọn và thuộc tính cá nhân

Bảng 3.44. UC-039 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng sở hữu hồ sơ |
| Tiền điều kiện | Có phiên và workspace scope theo API. |
| Kích hoạt | Thêm, đọc, sửa hoặc xóa hồ sơ cá nhân. |
| Luồng chính | 1. Đọc preferences/attributes của chính người dùng.<br>2. Gửi giá trị mới hoặc chọn mục cần sửa/xóa.<br>3. Backend xác thực scope và ghi dữ liệu theo loại.<br>4. UI cập nhật hồ sơ để các lần sử dụng tiếp theo đọc dữ liệu hiện hành. |
| Thay thế / ngoại lệ | Dữ liệu schema sai hoặc mục không thuộc user: từ chối.<br>Không tự biến suy đoán từ Chat thành thuộc tính đã xác nhận. |
| Hậu điều kiện | Preferences/attributes cá nhân được quản lý đúng scope. |
| Quy tắc / giới hạn | Không đồng nhất tùy chọn cá nhân với bằng chứng năng lực học tập.<br>Không lộ thuộc tính cho người cùng workspace chỉ vì cùng hội thoại. |

UC-040. Xem thống kê và sức khỏe bộ nhớ

Bảng 3.45. UC-040 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Chủ bộ nhớ |
| Tiền điều kiện | Có phiên và quyền scope. |
| Kích hoạt | Mở thống kê bộ nhớ. |
| Luồng chính | 1. Yêu cầu stats, health score, usage analytics hoặc top facts.<br>2. Backend tổng hợp dữ liệu trong scope.<br>3. Trả số liệu và giới hạn của chỉ số.<br>4. UI hiển thị trạng thái có dữ liệu/rỗng/lỗi riêng biệt. |
| Thay thế / ngoại lệ | Chưa có dữ kiện: hiển thị rỗng hợp lệ.<br>Lỗi truy vấn không được giả số 0 để trông như thành công. |
| Hậu điều kiện | Người dùng thấy mức sử dụng bộ nhớ hiện có. |
| Quy tắc / giới hạn | Health score là chỉ số hệ thống, không phải đánh giá sức khỏe con người.<br>Không suy độ đúng semantic của mọi fact từ tần suất sử dụng. |

### 3.8.9. Nhóm tra cứu

![Sơ đồ hoặc giao diện minh họa](assets/report_media/c9b32e855427b198.png)

Hình 3.10. Ca sử dụng nhóm tra cứu

UC-041. Tìm kiếm hợp nhất và xem dòng thời gian

Bảng 3.46. UC-041 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên workspace |
| Tiền điều kiện | Có quyền trên workspace tìm kiếm. |
| Kích hoạt | Nhập từ khóa hoặc mở chi tiết kết quả. |
| Luồng chính | 1. Gửi query cùng bộ lọc trong phạm vi workspace.<br>2. Service tìm các loại đối tượng được hỗ trợ với ACL tương ứng.<br>3. Người dùng mở timeline hoặc details của kết quả.<br>4. Backend kiểm lại quyền đối tượng trước khi trả chi tiết. |
| Thay thế / ngoại lệ | Không có kết quả: trả rỗng hợp lệ.<br>Biết ID kết quả ngoài scope không được truy cập details. |
| Hậu điều kiện | Có kết quả và chi tiết được phép. |
| Quy tắc / giới hạn | Không xem search index như một đường bypass quyền.<br>Kết quả tìm không tự là citation được câu trả lời kiểm chứng. |

UC-042. Tra cứu metadata học liệu bằng công cụ nội bộ

Bảng 3.47. UC-042 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên workspace |
| Tiền điều kiện | Có quyền workspace và nguồn được chọn hợp lệ. |
| Kích hoạt | Gửi lệnh thống kê hoặc mở API tools. |
| Luồng chính | 1. Xác định công cụ đếm/liệt kê/tìm theo tên, loại, ngày hoặc dung lượng.<br>2. Backend kiểm membership và scope tài liệu.<br>3. Thực hiện query DB và trả kết quả có cấu trúc.<br>4. Trình bày tự nhiên cùng database provenance khi dùng trong Chat. |
| Thay thế / ngoại lệ | Tool timeout/lỗi phải báo đúng, không rơi tiếp vào RAG để bịa số liệu.<br>Tài liệu chọn ngoài workspace bị từ chối. |
| Hậu điều kiện | Có kết quả metadata đúng phạm vi và thời điểm truy vấn. |
| Quy tắc / giới hạn | Đường deterministic metadata không cần gọi LLM chỉ để đếm dữ liệu.<br>Database provenance không giả thành citation Chunk; không hỗ trợ web/calculator tùy ý trong Chat policy. |

### 3.8.10. Nhóm quan sát và phản hồi

![Sơ đồ hoặc giao diện minh họa](assets/report_media/5bcf47e8d1576a84.png)

Hình 3.11. Ca sử dụng nhóm quan sát và phản hồi

UC-043. Xem thống kê sử dụng và chi phí AI

Bảng 3.48. UC-043 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có quyền thống kê |
| Tiền điều kiện | Có dữ liệu usage thuộc phạm vi được endpoint cho phép. |
| Kích hoạt | Mở analytics. |
| Luồng chính | 1. Chọn thời gian/provider/model theo tham số schema.<br>2. Service tổng hợp summary, daily, provider/model và cost.<br>3. Đọc dashboard stats hoặc recent activity khi cần.<br>4. UI hiển thị đơn vị, dữ liệu rỗng hoặc lỗi rõ ràng. |
| Thay thế / ngoại lệ | Không có dữ liệu giá tin cậy: không gán chi phí thực đo giả.<br>API lỗi không được biến thành toàn bộ số 0. |
| Hậu điều kiện | Có số liệu theo scope và khoảng thời gian được yêu cầu. |
| Quy tắc / giới hạn | Estimated cost khác hóa đơn provider; quota khác chi phí.<br>Lượt gọi thành công/latency không chứng minh chất lượng câu trả lời. |

UC-044. Đánh giá hoặc báo cáo câu trả lời

Bảng 3.49. UC-044 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Thành viên có quyền đọc câu trả lời |
| Tiền điều kiện | Có message hợp lệ và còn quyền conversation. |
| Kích hoạt | Bấm thích, không thích hoặc báo cáo. |
| Luồng chính | 1. Xác định message được phản hồi.<br>2. Gửi loại phản hồi và chi tiết được schema chấp nhận.<br>3. Service kiểm scope và ghi nhận theo cơ chế feedback hiện hành.<br>4. Đọc summary để xem số liệu đang có. |
| Thay thế / ngoại lệ | Message ngoài scope/không tồn tại: từ chối.<br>Tiến trình khởi động lại có thể mất summary đang ở RAM; không coi như durable audit. |
| Hậu điều kiện | Phản hồi được ghi nhận trong cơ chế hiện hành. |
| Quy tắc / giới hạn | Các bảng pattern_feedback/pattern_metrics/routing_adjustments/meta_pattern_usage chưa có flow runtime DB tương ứng.<br>Không mô tả feedback hiện tại như hệ thống tự học chất lượng bền vững đã triển khai. |

UC-045. Nhận thông báo và lời nhắc ôn tập

Bảng 3.50. UC-045 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có phiên; client cho phép cơ chế nhắc theo cấu hình. |
| Kích hoạt | Mở hộp thư hoặc tới thời điểm client kiểm lời nhắc. |
| Luồng chính | 1. Lấy hộp thư thông báo của chính người dùng.<br>2. Gọi kiểm tra review reminder theo điều kiện UI.<br>3. Mở thông báo và đánh dấu đã đọc một hoặc toàn bộ.<br>4. Client revalidate số chưa đọc và danh sách. |
| Thay thế / ngoại lệ | Không có nội dung đến hạn: hiển thị rỗng.<br>Thông báo không thuộc người nhận: không cho sửa trạng thái đọc. |
| Hậu điều kiện | Inbox và trạng thái đã đọc đúng người nhận. |
| Quy tắc / giới hạn | Client kiểm reminder không đồng nghĩa đã có server push/background notification khi trình duyệt đóng.<br>Không dùng global unread count của user khác. |

UC-047. Giám sát pattern, hệ thống và xuất dashboard

Bảng 3.51. UC-047 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng / ADMIN theo dependency từng API |
| Tiền điều kiện | Có quyền phù hợp từng dashboard; nguồn monitoring hoạt động. |
| Kích hoạt | Mở dashboard hoặc xuất báo cáo monitoring. |
| Luồng chính | 1. Lấy pattern/system/comparison dashboard hoặc danh sách pattern.<br>2. Backend tổng hợp các chỉ số đang được monitor hỗ trợ.<br>3. Chọn xuất JSON/HTML nếu cần.<br>4. UI hiển thị health summary và trạng thái thiếu dữ liệu. |
| Thay thế / ngoại lệ | API yêu cầu ADMIN phải từ chối user thường.<br>Dữ liệu RAM reset hoặc chưa có sample không được trình bày như lịch sử bền vững đầy đủ. |
| Hậu điều kiện | Có dashboard/export theo quyền và dữ liệu thực. |
| Quy tắc / giới hạn | Pattern metrics hiện không tự đồng nghĩa đã ghi vào bảng ORM dormant.<br>Monitoring latency không phải thực nghiệm chất lượng khoa học. |

UC-048. Kiểm tra sức khỏe và khả năng phục vụ

Bảng 3.52. UC-048 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Client giám sát; người gọi theo quyền từng probe |
| Tiền điều kiện | API có thể tiếp nhận request. |
| Kích hoạt | Load balancer hoặc người quản trị gọi health/probe. |
| Luồng chính | 1. Gọi liveness/readiness hoặc health API tương ứng.<br>2. Service kiểm thành phần theo độ sâu probe.<br>3. Đọc provider health/history khi có quyền.<br>4. Dùng trạng thái để vận hành, không thay live inference test. |
| Thay thế / ngoại lệ | Readiness có thể không đạt dù process vẫn sống.<br>Provider health tốt không chứng minh account/model cụ thể còn quota hoặc được subscription cho phép. |
| Hậu điều kiện | Có kết quả probe đúng loại kiểm tra. |
| Quy tắc / giới hạn | /api/health là liveness public theo source.<br>Một probe thành công không phải chứng nhận toàn hệ thống production. |

### 3.8.11. Nhóm quản trị

![Sơ đồ hoặc giao diện minh họa](assets/report_media/f4d1c4da207403d2.png)

Hình 3.12. Ca sử dụng nhóm quản trị

UC-046. Tạo thông báo quản trị

Bảng 3.53. UC-046 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | ADMIN |
| Tiền điều kiện | ADMIN đang hoạt động và còn phiên hợp lệ. |
| Kích hoạt | Gửi thông báo từ chức năng quản trị. |
| Luồng chính | 1. Nhập nội dung và người nhận theo schema.<br>2. Backend kiểm quyền ADMIN và validate dữ liệu.<br>3. Tạo thông báo trong phạm vi yêu cầu hợp lệ.<br>4. Người nhận thấy thông báo khi hộp thư được tải lại. |
| Thay thế / ngoại lệ | Không phải ADMIN: 403.<br>Nội dung/người nhận không hợp lệ: từ chối thay vì gửi thành công giả. |
| Hậu điều kiện | Thông báo được lưu cho đúng người nhận. |
| Quy tắc / giới hạn | Không tự suy có email/push ngoài cơ chế đã triển khai.<br>Quyền tạo thông báo không thay quyền đọc bộ nhớ riêng của người nhận. |

UC-051. Quản trị người dùng và bảo vệ tài khoản quản trị cuối

Bảng 3.54. UC-051 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | ADMIN đang hoạt động |
| Tiền điều kiện | Có phiên ADMIN; thao tác đúng phạm vi quản trị. |
| Kích hoạt | Mở danh sách người dùng hoặc thay đổi tài khoản. |
| Luồng chính | 1. Liệt kê/tìm người dùng, tạo tài khoản hoặc cập nhật hồ sơ/avatar.<br>2. Với đổi role/activation, lấy khóa giao dịch và kiểm lại ADMIN của người gọi.<br>3. Bảo vệ invariant còn ít nhất một ADMIN đang hoạt động.<br>4. Đặt lại mật khẩu hoặc thu hồi session khi cần; trả kết quả quản trị. |
| Thay thế / ngoại lệ | Hai ADMIN đồng thời hạ/vô hiệu hóa nhau phải bị serialize và kiểm lại quyền.<br>Không được vô hiệu hóa/hạ quyền ADMIN hoạt động cuối; dữ liệu/avatar không hợp lệ bị từ chối. |
| Hậu điều kiện | Tài khoản và session phản ánh thao tác hợp lệ; invariant quản trị được giữ. |
| Quy tắc / giới hạn | Hệ thống duy trì ít nhất một tài khoản quản trị đang hoạt động.<br>Quyền ADMIN toàn cục không mặc định bỏ private ACL của Agent/Memori.<br>Riêng GET avatar là public có chủ đích để thẻ img trình duyệt đọc được; upload/xóa avatar và quản trị hồ sơ vẫn kiểm ADMIN. Không suy toàn bộ /admin đều public từ ngoại lệ ảnh này. |

UC-052. Quản trị workspace và chuyển chủ sở hữu

Bảng 3.55. UC-052 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | ADMIN |
| Tiền điều kiện | Có phiên ADMIN và workspace/người dùng hợp lệ. |
| Kích hoạt | Quản trị workspace của người dùng. |
| Luồng chính | 1. Đọc workspace của user hoặc tạo workspace theo yêu cầu quản trị.<br>2. Chọn cập nhật/xóa workspace, sửa/gỡ membership hoặc chuyển OWNER.<br>3. Khóa workspace dùng chung với flow membership thông thường và kiểm lại dữ liệu hiện hành.<br>4. Commit thay đổi và trả danh sách/quyền mới. |
| Thay thế / ngoại lệ | Mục tiêu không hợp lệ hoặc không đáp ứng invariant ownership: từ chối.<br>Chuyển đồng thời không được để hai OWNER hoặc để OWNER cũ ghi tiếp sau khi đã mất quyền. |
| Hậu điều kiện | Workspace và membership nhất quán với ownership cuối. |
| Quy tắc / giới hạn | Chuyển OWNER là flow quản trị riêng, không giả thành member role update thông thường.<br>Khóa và refresh membership sau khi chờ để tránh quyền stale. |

### 3.8.12. Nhóm tiện ích media

![Sơ đồ hoặc giao diện minh họa](assets/report_media/e2f52afcfbc4ec7b.png)

Hình 3.13. Ca sử dụng nhóm tiện ích media

UC-049. Nhập câu hỏi bằng giọng nói

Bảng 3.56. UC-049 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng đã đăng nhập |
| Tiền điều kiện | Có audio hợp lệ; dịch vụ ASR và môi trường xử lý khả dụng. |
| Kích hoạt | Ghi âm hoặc tải audio để chuyển văn bản. |
| Luồng chính | 1. Đọc trạng thái hỗ trợ voice nếu cần.<br>2. Gửi audio theo định dạng/giới hạn API.<br>3. Backend kiểm dữ liệu và thực hiện phiên âm.<br>4. Trả văn bản để người dùng kiểm tra trước khi gửi Chat. |
| Thay thế / ngoại lệ | Audio rỗng/sai định dạng/quá giới hạn: từ chối.<br>ASR/môi trường lỗi: thông báo lỗi xử lý, không tự gửi transcript giả. |
| Hậu điều kiện | Có transcript hoặc lỗi rõ ràng. |
| Quy tắc / giới hạn | Phiên âm là tool, không tự là câu trả lời LLM.<br>Không gắn độ đúng tuyệt đối cho transcript. |

UC-050. Tạo ảnh bằng công cụ ảnh

Bảng 3.57. UC-050 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Tác nhân | Người dùng có cấu hình provider phù hợp |
| Tiền điều kiện | Có quyền gọi API và model ảnh đủ điều kiện. |
| Kích hoạt | Chọn model ảnh và gửi prompt. |
| Luồng chính | 1. Lấy danh sách model hỗ trợ tạo ảnh.<br>2. Nhập prompt và tùy chọn được schema cho phép.<br>3. Service gọi model/account theo policy ảnh.<br>4. Trả ảnh hoặc dữ liệu đầu ra đúng contract. |
| Thay thế / ngoại lệ | Model không hỗ trợ ảnh, không có quyền, hết quota hoặc trả ảnh lỗi: báo lỗi tương ứng.<br>Không dùng model tạo ảnh để giả đọc hình upload; vision là đường khác. |
| Hậu điều kiện | Có ảnh đầu ra khi provider thành công. |
| Quy tắc / giới hạn | Endpoint tiện ích không tự bảo đảm đã lưu artifact Study hoặc message Chat.<br>Ảnh AI có thể sai chữ/công thức; không dùng làm bằng chứng factual. |

### 3.8.13. Nhóm tương thích legacy

![Sơ đồ hoặc giao diện minh họa](assets/report_media/93c3a30f28378001.png)

Hình 3.14. Ca sử dụng nhóm tương thích legacy

UC-053. Kiểm kê OAuth CloudCode legacy

Bảng 3.58. UC-053 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Phạm vi | Legacy / hạn chế; không thuộc đường liên kết CloudCode khuyến nghị. |
| Tác nhân | Người gọi route legacy; Google |
| Tiền điều kiện | Route legacy vẫn được mount trong source hiện hành. |
| Kích hoạt | Gọi /api/v1/oauth/* trực tiếp. |
| Luồng chính | 1. Route login tạo URL Google theo cấu hình legacy.<br>2. Callback nhận code/state và xử lý credential theo implementation legacy.<br>3. Trang accounts trả HTML danh sách theo handler hiện hành. |
| Thay thế / ngoại lệ | Thiếu cấu hình hoặc callback lỗi: trả phản hồi legacy tương ứng.<br>Không có dependency JWT và state cố định ở flow này: không mô tả là liên kết account cá nhân đã harden. |
| Hậu điều kiện | Ghi nhận contract legacy đang tồn tại, không khuyến nghị dùng làm flow sản phẩm. |
| Quy tắc / giới hạn | Ưu tiên /api/v1/cloudcode/oauth/*; cần đánh giá/retire legacy riêng.<br>Đặc tả này không sửa lỗ hổng hoặc chứng nhận an toàn của legacy. |

UC-054. Kiểm kê RAG compatibility chưa hoàn thiện

Bảng 3.59. UC-054 – đặc tả chi tiết

| Mục | Nội dung |
|---|---|
| Phạm vi | Compatibility / placeholder; không phải Use Case RAG hoàn chỉnh đã triển khai. |
| Tác nhân | Người gọi compatibility API |
| Tiền điều kiện | /api/rag được mount; hành vi tùy cờ cấu hình. |
| Kích hoạt | Gọi status, ingest hoặc query compatibility. |
| Luồng chính | 1. Đọc status để biết trạng thái cấu hình.<br>2. Nếu gọi ingest, handler kiểm cờ nhưng hiện còn placeholder.<br>3. Nếu gọi query, handler gọi provider trực tiếp và trả contexts rỗng theo source. |
| Thay thế / ngoại lệ | RAG bị tắt: handler có thể trả 501 theo nhánh.<br>Không có JWT dependency tại router; không dùng đường này thay Chat có ACL. |
| Hậu điều kiện | Phản ánh đúng hành vi compatibility, không có bằng chứng đã ingest/retrieve thật. |
| Quy tắc / giới hạn | Không mô tả /api/rag/query như hybrid multimodal RAG.<br>API upload và /api/v1/chat/stream mới là đường sản phẩm tương ứng. |

### 3.8.14. Biến thể theo 16 loại tác vụ học tập

Bảng 3.60. Điều kiện riêng của từng loại sản phẩm

| Loại | Xử lý / đầu ra | Điều kiện |
|---|---|---|
| summary | Rút ý chính, giữ dữ kiện theo mức short/standard/detailed.<br>Artifact Markdown. | Nguồn và summary_level.<br>Không bỏ gate nguồn/ngôn ngữ. |
| study_guide | Tổ chức mục tiêu, kiến thức nền, ví dụ, tự kiểm tra và checklist.<br>Artifact sổ tay. | Nguồn và mục tiêu học.<br>Không chỉ lặp bản tóm tắt. |
| key_concepts | Trích định nghĩa, quy tắc/công thức, điều kiện áp dụng và lỗi dễ nhầm.<br>Bảng khái niệm. | Nguồn chứa thuật ngữ.<br>Không bịa công thức khi nguồn không có. |
| faq | Sinh câu hỏi, gợi ý, đáp án, giải thích và ví dụ để tự đối chiếu.<br>Artifact hỏi đáp. | Nguồn và yêu cầu luyện tập.<br>Khác Quiz chấm điểm server; không tự ghi điểm khách quan. |
| quiz | Sinh câu hỏi, lựa chọn, đáp án và giải thích; lưu bộ quiz.<br>StudyQuizSet. | Nguồn và count theo schema.<br>Làm/chấm bài theo UC-031; không tin điểm client. |
| flashcards | Sinh mặt trước/mặt sau; mỗi thẻ một đơn vị kiến thức.<br>StudyFlashcardDeck. | Nguồn và count theo schema.<br>Ôn tập theo UC-032; tự đánh giá khác mastery được kiểm chứng. |
| mock_exam | Sinh trắc nghiệm/tự luận, thang điểm, hướng dẫn chấm tách phần đề.<br>Artifact đề thi. | Nguồn và cấu trúc đề.<br>Không phải phòng thi chống gian lận hoặc tự chấm mọi câu tự luận. |
| case_study | Tạo bối cảnh, dữ kiện, nhiệm vụ, gợi ý và tiêu chí đánh giá.<br>Artifact tình huống. | Nguồn có kiến thức áp dụng.<br>Không thêm dữ kiện giả thành nguồn thật. |
| mind_map | Tạo chủ đề trung tâm, nhánh chính và ý con để UI dựng cây.<br>Artifact phân cấp. | Nguồn và chủ đề.<br>Node ngắn; sơ đồ không phải nguồn factual mới. |
| canvas_board | Tạo cột/thẻ theo thứ tự học hoặc quy trình.<br>Artifact bảng luồng. | Nguồn và quy trình/chủ đề.<br>Không tự suy quan hệ nhân quả ngoài nguồn. |
| compare_sources | Giữ từng nguồn; lập ma trận tiêu chí, đồng thuận và khác biệt.<br>Artifact so sánh. | Ít nhất hai tài liệu phân biệt, đọc được, được phép.<br>Không bịa mâu thuẫn hoặc gộp nguồn thành một. |
| annotated_reading | Chọn đoạn, nhãn, diễn giải, tầm quan trọng và câu hỏi bên lề.<br>Artifact đọc sâu. | Nguồn có trích đoạn.<br>Phân biệt nguyên văn và diễn giải; không vượt nguồn. |
| study_plan | Phân bổ mục tiêu, nội dung, thực hành, tự kiểm tra và checklist.<br>Artifact kế hoạch. | Nguồn và mục tiêu/thời gian.<br>Đề xuất không phải cam kết; approval Agent vẫn theo UC-022. |
| audio_script | Tạo hội thoại hai vai theo phân đoạn; xuất âm thanh qua UC-034.<br>Artifact kịch bản, MP3 khi export đạt. | Nguồn/ngôn ngữ; TTS khả dụng khi xuất âm thanh.<br>Kịch bản completed không tự có MP3; đo duration tệp thực. |
| exam_outline | Tạo chủ đề, ưu tiên/trọng số, dạng câu hỏi và checklist làm chủ.<br>Artifact đề cương. | Nguồn và phạm vi ôn.<br>Trọng số gợi ý không phải dự đoán đề thi chính thức. |
| five_min_lesson | Tạo lời dẫn/cảnh, storyboard, kiểm media; xuất MP4 qua UC-034.<br>Artifact bài giảng, MP4 khi export đạt. | Nguồn/ngôn ngữ hợp lệ; ảnh/TTS và môi trường media khi xuất.<br>Preview khác MP4; kiểm ảnh/chữ/công thức và duration thực. |

### 3.8.15. Agent riêng

![Sơ đồ hoặc giao diện minh họa](assets/report_media/cee5c6358cc9a8a8.png)

Hình 3.15. Ca sử dụng agent riêng

UC-055. Quản lý Agent và phiên bản cấu hình

Bảng 3.61. Đặc tả UC-055

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Người dùng được quản lý Agent trong workspace; model và nguồn hợp lệ. |
| Kích hoạt | Mở danh sách Agent hoặc cấu hình trong hội thoại. |
| Luồng chính | 1. Mở danh sách Agent hoặc cấu hình trong hội thoại.<br>2. Tạo hoặc sửa tên, vai trò, chỉ dẫn, model, nguồn và trạng thái.<br>3. Dịch vụ kiểm quyền, schema và phiên bản rồi lưu revision; có thể nhân bản hoặc xóa theo quyền. |
| Luồng thay thế / lỗi | Revision cũ hoặc đối tượng không còn quyền: từ chối cập nhật.<br>Cấu hình không hợp lệ không được trở thành snapshot của lượt mới. |
| Hậu điều kiện | Agent và lịch sử phiên bản được lưu; lượt thực thi giữ đúng snapshot đã chốt. |
| Ràng buộc | Đổi cấu hình không được âm thầm đổi quyền của lượt đang chạy. |
| Giao diện lập trình liên quan | DELETE /api/v1/agents/{agent_id}<br>GET /api/v1/agents<br>GET /api/v1/agents/{agent_id}<br>GET /api/v1/agents/{agent_id}/revisions<br>POST /api/v1/agents<br>POST /api/v1/agents/{agent_id}/clone<br>PUT /api/v1/agents/{agent_id} |

UC-056. Gắn kỹ năng và giới hạn công cụ

Bảng 3.62. Đặc tả UC-056

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Agent và kỹ năng thuộc phạm vi người dùng được phép sử dụng. |
| Kích hoạt | Chọn kỹ năng trong cấu hình Agent. |
| Luồng chính | 1. Chọn kỹ năng trong cấu hình Agent.<br>2. Xem hoặc quản lý nội dung kỹ năng; gắn các kỹ năng và nguồn được phép.<br>3. Lượt chạy nạp chỉ dẫn kỹ năng theo snapshot; registry vẫn kiểm schema, grant, rủi ro và ngân sách cho từng tool. |
| Luồng thay thế / lỗi | Kỹ năng bị xóa hoặc phiên bản sai: từ chối hoặc yêu cầu nạp lại.<br>Lệnh trong prompt không thể tự cấp công cụ. |
| Hậu điều kiện | Kỹ năng hỗ trợ phương pháp thực hiện, không mở rộng ACL. |
| Ràng buộc | Chỉ dẫn kỹ năng không phải một tác tử con và không phải giấy phép gọi tool. |
| Giao diện lập trình liên quan | DELETE /api/v1/agents/skills/{skill_id}<br>GET /api/v1/agents/skills<br>GET /api/v1/agents/skills/{skill_id}<br>POST /api/v1/agents/skills<br>PUT /api/v1/agents/skills/{skill_id}<br>PUT /api/v1/agents/{agent_id} |

UC-057. Trao đổi với Agent có vòng lặp độc lập

Bảng 3.63. Đặc tả UC-057

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Agent đang hoạt động và người dùng có quyền mở hội thoại của Agent. |
| Kích hoạt | Bấm trò chuyện với Agent và gửi mục tiêu. |
| Luồng chính | 1. Bấm trò chuyện với Agent và gửi mục tiêu.<br>2. Máy chủ chốt cấu hình, ngữ cảnh riêng, nguồn và ngân sách gốc.<br>3. Agent chọn hành động; gọi tool hợp lệ, nhận observation và tiếp tục trong giới hạn.<br>4. Đáp án được kiểm bằng chứng và quyền trước khi lưu cùng run và citations. |
| Luồng thay thế / lỗi | Thiếu dữ kiện: hỏi lại hoặc nêu giới hạn.<br>Lỗi provider, hủy hoặc hết ngân sách không được giả thành tool thành công. |
| Hậu điều kiện | Có đáp án đã lưu hoặc trạng thái chờ/lỗi đúng hợp đồng. |
| Ràng buộc | Agent riêng không mặc nhiên là subagent được spawn bởi một agent cha.<br>Lịch sử riêng và bộ nhớ riêng không tự nhập vào nhóm. |
| Giao diện lập trình liên quan | GET /api/v1/agents/{agent_id}/conversations<br>POST /api/v1/agents/{agent_id}/conversations<br>POST /api/v1/chat/stream |

UC-058. Quản lý bộ nhớ theo phạm vi Agent hoặc nhóm

Bảng 3.64. Đặc tả UC-058

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Người dùng có quyền với scope bộ nhớ và nội dung có xuất xứ hợp lệ. |
| Kích hoạt | Mở bộ nhớ trong cấu hình Agent hoặc hồ sơ nhóm. |
| Luồng chính | 1. Mở bộ nhớ trong cấu hình Agent hoặc hồ sơ nhóm.<br>2. Đọc, tạo, chỉnh sửa hoặc duyệt ứng viên; có thể xem lịch sử, gộp và khôi phục theo phiên bản.<br>3. Lượt chạy chỉ recall các mục đủ điều kiện trong đúng scope và kiểm lại lineage trước công bố. |
| Luồng thay thế / lỗi | Mục chưa duyệt, bị thu hồi hoặc lineage không còn hợp lệ không được dùng như fact đã xác nhận. |
| Hậu điều kiện | Bộ nhớ giữ chủ sở hữu, phiên bản và xuất xứ; thay đổi không lẫn Memori cá nhân. |
| Ràng buộc | Bộ nhớ Agent/nhóm và Memori cá nhân là các phạm vi khác nhau. |
| Giao diện lập trình liên quan | GET /api/v1/agents/memory/{scope_kind}/{scope_id}<br>GET /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/history<br>POST /api/v1/agents/memory/{scope_kind}/{scope_id}<br>POST /api/v1/agents/memory/{scope_kind}/{scope_id}/merge<br>POST /api/v1/agents/memory/{scope_kind}/{scope_id}/recall<br>POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/restore<br>POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/review<br>POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge<br>PUT /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id} |

### 3.8.16. Nhóm Agent

![Sơ đồ hoặc giao diện minh họa](assets/report_media/b9fbc766a0ba1668.png)

Hình 3.16. Ca sử dụng nhóm agent

UC-059. Tạo nhóm và cấu hình trưởng nhóm, thành viên

Bảng 3.65. Đặc tả UC-059

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Có các Agent được phép sử dụng trong workspace. |
| Kích hoạt | Tạo nhóm từ danh sách Agent. |
| Luồng chính | 1. Tạo nhóm từ danh sách Agent.<br>2. Chọn trưởng nhóm, thành viên, vai trò, chỉ dẫn, học liệu và giới hạn cộng tác.<br>3. Dịch vụ kiểm cấu hình rồi lưu; nút cấu hình mở hồ sơ trong trang hội thoại nhóm. |
| Luồng thay thế / lỗi | Thiếu trưởng nhóm, thành viên trùng hoặc nguồn sai quyền: không lưu cấu hình. |
| Hậu điều kiện | Nhóm có cấu hình hợp lệ gắn với hội thoại. |
| Ràng buộc | Nhóm gồm 2..8 thành viên kể cả trưởng nhóm; không mặc định hai worker.<br>Cấu hình nhóm không hợp tất cả quyền riêng của các Agent. |
| Giao diện lập trình liên quan | GET /api/v1/agents/conversations/{conversation_id}/group<br>GET /api/v1/agents/conversations/{conversation_id}/members<br>GET /api/v1/agents/groups<br>POST /api/v1/agents/conversations/{conversation_id}/members<br>POST /api/v1/agents/groups<br>PUT /api/v1/agents/conversations/{conversation_id}/group<br>PUT /api/v1/agents/conversations/{conversation_id}/members/{agent_id} |

UC-060. Phân công và thực thi nhiệm vụ phụ thuộc

Bảng 3.66. Đặc tả UC-060

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Hội thoại nhóm hợp lệ; công việc nằm trong ngân sách gốc và quyền nguồn. |
| Kích hoạt | Người dùng gửi yêu cầu cho trưởng nhóm. |
| Luồng chính | 1. Người dùng gửi yêu cầu cho trưởng nhóm.<br>2. Trưởng nhóm chọn tự xử lý hoặc tạo task có mục tiêu, người nhận và phụ thuộc.<br>3. Task store kiểm đồ thị; scheduler claim công việc sẵn sàng cho thành viên rảnh.<br>4. Mỗi thành viên tự chạy actor loop; commit kết quả trước khi mở phụ thuộc; trưởng nhóm tổng hợp kết quả thật. |
| Luồng thay thế / lỗi | Chu trình, task trùng hoặc vượt giới hạn bị từ chối.<br>Thành viên lỗi hoặc bận được thể hiện trên task; không được coi câu trả lời lead là mọi task đều đạt. |
| Hậu điều kiện | Task, attempt, kết quả và sự kiện có liên kết tới run gốc. |
| Ràng buộc | Concurrency phụ thuộc ready tasks, thành viên rảnh và ngân sách; không cố định hai.<br>Một thành viên chỉ có một claim đang hoạt động; kết quả cần qua fence trước commit. |
| Giao diện lập trình liên quan | GET /api/v1/agent-runs/{run_id}/tasks<br>POST /api/v1/chat/stream |

UC-061. Trao đổi giữa các thành viên và tổng hợp kết quả

Bảng 3.67. Đặc tả UC-061

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Người gửi/người nhận thuộc nhóm hiện hành và nội dung có thể công bố trong hội thoại. |
| Kích hoạt | Trưởng nhóm hoặc thành viên gửi thông điệp cho thành viên liên quan. |
| Luồng chính | 1. Trưởng nhóm hoặc thành viên gửi thông điệp cho thành viên liên quan.<br>2. Runtime kiểm người nhận và ghi thông điệp có danh tính, task và phạm vi.<br>3. Thành viên xử lý nhiệm vụ riêng; báo kết quả có nguồn; trưởng nhóm nhận kết quả và nói chuyện bằng @tên thành viên. |
| Luồng thay thế / lỗi | Không có người nhận hợp lệ hoặc scope thay đổi: từ chối.<br>Không tự công khai private prompt, private tool history hay bộ nhớ cá nhân. |
| Hậu điều kiện | Thông điệp công khai được quan sát, không thay thế hợp đồng kết quả task. |
| Ràng buộc | Trao đổi peer không phải spawn subagent tùy ý; @tên là cách thể hiện người nhận, không cấp quyền. |
| Giao diện lập trình liên quan | GET /api/v1/agent-runs/{run_id}/events<br>GET /api/v1/agent-runs/{run_id}/tasks<br>POST /api/v1/chat/stream |

UC-062. Theo dõi nhiệm vụ và kết quả thành viên

Bảng 3.68. Đặc tả UC-062

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Người dùng có quyền đọc run của hội thoại nhóm. |
| Kích hoạt | Mở tab Nhiệm vụ trong hồ sơ nhóm. |
| Luồng chính | 1. Mở tab Nhiệm vụ trong hồ sơ nhóm.<br>2. Chọn lượt; xem yêu cầu, điều phối, mục tiêu, người giao/nhận, phụ thuộc và tiến trình.<br>3. Đọc kết quả từng task và trạng thái terminal, phân biệt với đáp án tổng hợp. |
| Luồng thay thế / lỗi | Task còn chờ, thất bại hoặc bị hủy phải giữ trạng thái thật.<br>Không đọc run của người khác chỉ bằng ID. |
| Hậu điều kiện | Người dùng truy được cách phân công và kết quả, không cần xem chuỗi suy luận nội bộ. |
| Ràng buộc | completed của root không được diễn giải thành mọi task thành công hoặc đáp án đúng về học thuật. |
| Giao diện lập trình liên quan | GET /api/v1/agent-runs/{run_id}/contract<br>GET /api/v1/agent-runs/{run_id}/events<br>GET /api/v1/agent-runs/{run_id}/tasks |

### 3.8.17. Điều khiển lượt

![Sơ đồ hoặc giao diện minh họa](assets/report_media/98e44ccde9cb7dfd.png)

Hình 3.17. Ca sử dụng điều khiển lượt

UC-063. Trả lời câu hỏi bổ sung hoặc duyệt hành động đang chờ

Bảng 3.69. Đặc tả UC-063

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Run thuộc người dùng và có yêu cầu chờ hợp lệ còn hạn. |
| Kích hoạt | Mở câu hỏi hoặc yêu cầu duyệt trên lượt Agent. |
| Luồng chính | 1. Mở câu hỏi hoặc yêu cầu duyệt trên lượt Agent.<br>2. Gửi câu trả lời hoặc chấp thuận/từ chối đúng wait ID, revision và nonce.<br>3. Máy chủ kiểm payload binding, nguồn, quyền và thời hạn rồi xếp tiếp tục đủ điều kiện. |
| Luồng thay thế / lỗi | Token dùng lại, scope đổi, hết hạn hoặc revision sai: không thực thi.<br>Từ chối không tạo tác dụng phụ; hành động không hỗ trợ không được tự động replay. |
| Hậu điều kiện | Chỉ hành động đã ràng buộc được tiếp tục; kết quả được ghi trong cùng hợp đồng run. |
| Ràng buộc | Actor wait approval khác HumanApproval của quyết định học sau khi workflow hoàn tất.<br>Không khẳng định mọi tool ghi đều có cơ chế duyệt chung. |
| Giao diện lập trình liên quan | GET /api/v1/agent-runs/{run_id}/wait/{wait_id}<br>POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision<br>POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply |

UC-064. Dừng và tiếp tục lượt đủ điều kiện

Bảng 3.70. Đặc tả UC-064

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Run thuộc người dùng; thao tác tiếp tục chỉ hiện khi hợp đồng cho phép. |
| Kích hoạt | Người dùng dừng lượt đang chạy hoặc mở lượt bị gián đoạn đủ điều kiện. |
| Luồng chính | 1. Người dùng dừng lượt đang chạy hoặc mở lượt bị gián đoạn đủ điều kiện.<br>2. Runtime ghi hủy hoặc trạng thái chờ và checkpoint, đóng claim theo fence.<br>3. Chỉ khi đủ điều kiện và có xác nhận của chủ lượt mới khôi phục actor; workflow P3 có cơ chế worker phục hồi riêng. |
| Luồng thay thế / lỗi | Không replay hành động ghi chưa biết kết quả.<br>Hết ngân sách, scope/revision đổi hoặc đã terminal không hợp lệ: từ chối tiếp tục. |
| Hậu điều kiện | Không tạo hai owner cùng xử lý hoặc thêm một đáp án thành công giả. |
| Ràng buộc | Actor recovery có điều kiện không phải durable execution vô hạn.<br>P3 non-edit auto recovery không phải cơ chế tự khởi động lại mọi Agent Team. |
| Giao diện lập trình liên quan | GET /api/v1/agent-runs/{run_id}/contract<br>POST /api/v1/agent-runs/{run_id}/stop<br>POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision<br>POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply |

### 3.8.18. Trợ lý Sổ tay

![Sơ đồ hoặc giao diện minh họa](assets/report_media/100f763e6cc40365.png)

Hình 3.18. Ca sử dụng trợ lý sổ tay

UC-065. Quản lý trang Sổ tay và phạm vi hội thoại

Bảng 3.71. Đặc tả UC-065

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Trang hoặc bản nháp thuộc workspace và người dùng hiện hành. |
| Kích hoạt | Mở trang Sổ tay hoặc lưu nội dung học vào Sổ tay. |
| Luồng chính | 1. Mở trang Sổ tay hoặc lưu nội dung học vào Sổ tay.<br>2. Trợ lý xác định page key, trạng thái trang và thread; bản nháp có thể được chuyển sang trang đã lưu.<br>3. Lịch sử được nạp đúng chủ thể và trang, không dùng lịch sử Conversation Chat thay thế. |
| Luồng thay thế / lỗi | Trang bị xóa, sai workspace hoặc bận thao tác ghi: từ chối an toàn, có thể nạp lại. |
| Hậu điều kiện | Trang và lịch sử trợ lý giữ đúng phạm vi. |
| Ràng buộc | Sổ tay không tự biến thành fact bộ nhớ cá nhân đã duyệt. |
| Giao diện lập trình liên quan | GET /api/v1/study/notebook-assistant/{page_key}<br>POST /api/v1/study/notebook-assistant/{page_key}/promote<br>POST /api/v1/study/outputs/notebook |

UC-066. Hỏi theo trang và quản lý luồng trao đổi

Bảng 3.72. Đặc tả UC-066

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Nguồn, trang, thread và model hợp lệ. |
| Kích hoạt | Chọn luồng hoặc tạo luồng trao đổi mới; nhập câu hỏi theo trang. |
| Luồng chính | 1. Chọn luồng hoặc tạo luồng trao đổi mới; nhập câu hỏi theo trang.<br>2. Adapter khóa writer, kiểm revision và idempotency rồi dựng ngữ cảnh qua TurnRuntime.<br>3. Trợ lý đọc nguồn theo quyền, kiểm câu trả lời và lưu cặp hỏi/đáp cùng receipt trước khi công bố. |
| Luồng thay thế / lỗi | Yêu cầu trùng trả kết quả phù hợp; thao tác cạnh tranh không tạo hai lượt ghi.<br>Đổi trang hoặc thread không được đưa đáp án vào trang mới. |
| Hậu điều kiện | Lịch sử đúng page/thread và có đáp án đã lưu hoặc lỗi thật. |
| Ràng buộc | Không dùng delegation loop tự do hoặc tự sửa trang. |
| Giao diện lập trình liên quan | DELETE /api/v1/study/notebook-assistant/{page_key}<br>GET /api/v1/study/notebook-assistant/{page_key}<br>GET /api/v1/study/notebook-assistant/{page_key}/threads<br>POST /api/v1/study/notebook-assistant/{page_key}/stream<br>POST /api/v1/study/notebook-assistant/{page_key}/threads |

UC-067. Hỏi về vùng chọn và neo đoạn văn

Bảng 3.73. Đặc tả UC-067

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Vùng chọn nằm trong phiên bản nội dung hiện hành của trang. |
| Kích hoạt | Bôi đen đoạn cần hỏi và gửi câu hỏi cho trợ lý. |
| Luồng chính | 1. Bôi đen đoạn cần hỏi và gửi câu hỏi cho trợ lý.<br>2. Lưu/đọc neo theo trang; đối chiếu nội dung và hash để tìm vị trí.<br>3. Trợ lý nhận đúng đoạn được chọn làm ngữ cảnh, không coi neo là nguồn tài liệu đã kiểm chứng. |
| Luồng thay thế / lỗi | Đoạn thay đổi hoặc không còn định vị được: báo neo không còn phù hợp, không gán nhầm đoạn. |
| Hậu điều kiện | Câu hỏi gắn với đoạn văn đã chọn trong đúng trang. |
| Ràng buộc | Neo là định vị ngữ cảnh, không phải cơ chế cho phép AI tự ghi nội dung. |
| Giao diện lập trình liên quan | GET /api/v1/study/notebook-assistant/{page_key}/anchors<br>PUT /api/v1/study/notebook-assistant/{page_key}/anchors |

UC-068. Chèn, sao chép hoặc xuất câu trả lời

Bảng 3.74. Đặc tả UC-068

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Có đáp án trợ lý và trang đích hợp lệ khi chèn. |
| Kích hoạt | Chọn biểu tượng Chèn, Sao chép hoặc Tải trên câu trả lời. |
| Luồng chính | 1. Chọn biểu tượng Chèn, Sao chép hoặc Tải trên câu trả lời.<br>2. Sao chép/xuất là thao tác rõ ràng của người dùng; chèn kiểm lại trang hiện hành và xung đột phiên bản.<br>3. Chỉ lưu thay đổi khi người dùng yêu cầu, không mở quy trình đề xuất sửa tự động. |
| Luồng thay thế / lỗi | Trang đã thay đổi: yêu cầu xác nhận/nạp lại thay vì ghi đè âm thầm.<br>Không dùng API proposal tương thích như một chức năng UI đang mở. |
| Hậu điều kiện | Nội dung chỉ được chèn khi có hành động của người dùng. |
| Ràng buộc | Các nút thao tác là icon có nhãn trợ năng; đề xuất sửa không thuộc UI hiện hành. |
| Giao diện lập trình liên quan | GET /api/v1/study/notebook-assistant/{page_key} |

### 3.8.19. Hành trình học

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8b738bf91bea2dc7.png)

Hình 3.19. Ca sử dụng hành trình học

UC-069. Xem lộ trình và tiến độ học đã lưu

Bảng 3.75. Đặc tả UC-069

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Có hồ sơ và nội dung hành trình học được lưu theo quyền. |
| Kích hoạt | Mở Hành trình học từ giao diện học tập. |
| Luồng chính | 1. Mở Hành trình học từ giao diện học tập.<br>2. Đọc đề cương, mục tiêu, trạng thái và tiến độ đã lưu; mở nội dung học liên quan khi có.<br>3. Không yêu cầu thiết lập mới hoặc chạy nghiên cứu nội bộ trên màn hình này. |
| Luồng thay thế / lỗi | Chưa có dữ liệu: hiển thị trạng thái rỗng, không bịa lộ trình.<br>API ghi cũ còn được kiểm quyền nhưng không có nghĩa UI có biểu mẫu tương ứng. |
| Hậu điều kiện | Người dùng xem được hành trình hiện có; không có tác vụ sinh ngoài ý muốn. |
| Ràng buộc | Hành trình học là giao diện chỉ xem; không đồng nhất với ranker ra quyết định. |
| Giao diện lập trình liên quan | GET /api/v1/learning/journeys/{key} |

### 3.8.20. Tệp đã tạo

![Sơ đồ hoặc giao diện minh họa](assets/report_media/e35c6bad9c3fb355.png)

Hình 3.20. Ca sử dụng tệp đã tạo

UC-070. Tìm nguồn gốc và tải tệp do tác tử tạo

Bảng 3.76. Đặc tả UC-070

| Mục | Đặc tả |
|---|---|
| Tác nhân | Người dùng có quyền trong workspace |
| Tiền điều kiện | Người dùng có quyền với tệp và hội thoại tạo ra tệp. |
| Kích hoạt | Mở danh sách tệp đúng Chat, Agent hoặc nhóm. |
| Luồng chính | 1. Mở danh sách tệp đúng Chat, Agent hoặc nhóm.<br>2. Lọc theo hội thoại/tác tử khi phù hợp; xem tên tệp, nguồn gốc, kiểu và thời gian.<br>3. Mở hoặc tải qua endpoint kiểm quyền; Agent/nhóm đặt danh sách trong cấu hình/hồ sơ thay vì trộn mọi tệp workspace. |
| Luồng thay thế / lỗi | Tệp bị xóa hoặc namespace sai: không tải.<br>Không đoán nguồn gốc chỉ từ phần mở rộng hoặc tên tệp trùng nhau. |
| Hậu điều kiện | Tệp được truy xuất trong đúng scope, phân biệt với học liệu gốc được gắn. |
| Ràng buộc | Trợ lý Sổ tay dùng thao tác xuất câu trả lời; không bắt buộc có kho tạo tệp riêng. |
| Giao diện lập trình liên quan | GET /api/v1/agents/conversations/{conversation_id}/files |

# CHƯƠNG 4. KIẾN TRÚC VÀ PHƯƠNG PHÁP ĐỀ XUẤT

## 4.1. Kiến trúc tổng thể và ba trọng tâm

TheDocAI được tổ chức thành giao diện web, API, các bộ thực thi theo loại tương tác và các dịch vụ dùng chung. Giao diện React/TypeScript giao tiếp FastAPI qua HTTP và SSE. Các dịch vụ bằng chứng, ngữ cảnh, mô hình, ngân sách và kiểm quyền được tái sử dụng, trong khi dữ liệu của người dùng, hội thoại, Agent và trang Sổ tay được xác định theo phạm vi riêng.

Lớp thực thi có ba cấu trúc khác nhau. Chat có thể dùng trả lời trực tiếp, RAG hoặc workflow nhiều bước. Agent riêng và nhóm dùng vòng lặp hành động của từng tác tử; nhóm bổ sung bảng nhiệm vụ và bộ lập lịch. Trợ lý Sổ tay dùng ngữ cảnh theo trang và luồng trao đổi, còn tác vụ tạo sản phẩm học tập có hàng đợi riêng. Dùng chung dịch vụ không có nghĩa mọi yêu cầu chạy cùng một đồ thị hoặc chia sẻ toàn bộ lịch sử.

Ba trọng tâm của đề tài được liên kết bằng thông tin có xuất xứ: học liệu đa phương thức cung cấp căn cứ; cơ chế tác tử thực hiện phân tích và phối hợp; hồ sơ học tập cung cấp quan sát cho đề xuất cá nhân. Kiểm chứng và công bố tạo ranh giới giữa kết quả trung gian với nội dung người dùng nhận được. Hạ tầng lưu trữ, hàng đợi và giao diện hỗ trợ chuỗi xử lý này nhưng không tự trở thành đóng góp thuật toán.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/738b287df4ca0098.png)

Hình 4.1. Kiến trúc tổng thể và các bộ thực thi của TheDocAI

## 4.2. Tiền xử lý và công bố chỉ mục đa phương thức

### 4.2.1. Tiếp nhận và chuẩn hóa nguồn

Nguồn được đưa vào bằng multipart, presigned upload hoặc URL được chấp nhận. Admission kiểm quyền, định dạng, kích thước và checksum. Worker tạo biểu diễn canonical schema v2 từ parser-native page/block; chỉ dùng Markdown fallback khi không có cấu trúc tốt hơn. Tệp gốc vẫn được giữ để đối chiếu.

Docling xử lý cấu trúc PDF số, DOCX, PPTX và XLSX. Ảnh hoặc trang scan dùng Tesseract Best theo ngôn ngữ, có PP-OCRv5 mobile fallback; PPStructureV3 là chế độ tùy chọn cho cấu trúc scan. Audio ưu tiên đường ASR cấu hình của user, sau đó local faster-whisper theo policy. Không dùng LLM để tự viết lại dữ kiện trong bước làm sạch.

Bảng 4.1. Phạm vi nguồn đầu vào và biểu diễn bằng chứng

| Nhóm nguồn | Định dạng tiếp nhận | Biểu diễn và định vị | Giới hạn |
|---|---|---|---|
| Tài liệu | pdf, docx, pptx, xlsx | Văn bản, bảng, ảnh; trang/slide/sheet/ô khi parser cung cấp | Chất lượng phụ thuộc cấu trúc; PDF scan cần OCR |
| Ảnh | jpg, jpeg, png, bmp, tif, tiff, webp, gif | Pixel, OCR và asset ảnh; vùng bao và neo chunk | Tiếp nhận ảnh không đồng nghĩa hiểu chuyển động GIF hoặc mọi kiểu TIFF |
| Văn bản/cấu trúc | txt, md, csv, json, rtf, odt, html, xhtml | Đoạn, mục, bảng hoặc dữ liệu chuẩn hóa | HTML/URL chịu kiểm soát truy cập; dữ kiện số và phủ định được giữ |
| Âm thanh | mp3, wav, ogg, oga, flac, m4a, aac, opus | Bản phiên âm và đoạn có mốc thời gian | Khai thác qua ASR, chưa có embedding waveform |
| Nguồn trực tuyến | URL nội dung và YouTube transcript | Văn bản, URL và thông tin xuất xứ | Transcript phụ thuộc khả năng cung cấp; không tải video đầu vào |
| Video mới | Không thuộc nhóm tiếp nhận hiện hành | Chỉ giữ đường tương thích cho dữ liệu cũ | Upload mới bị vô hiệu hóa |

Cấu hình tiếp nhận gồm 28 phần mở rộng, với giới hạn mặc định 50 MiB mỗi tệp. Kiểm định dạng và cấu trúc diễn ra trước công bố chỉ mục; khả năng nhận một phần mở rộng được phân biệt với độ chính xác trích xuất trên nội dung cụ thể. Quét tệp độc hại có các chế độ disabled, optional và required; tại đợt kiểm tra môi trường ngày 25/10, chế độ được ghi nhận là disabled. Khi áp dụng required, lỗi kết nối bộ quét dẫn đến từ chối tiếp nhận.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/3ede8b37e5088108.png)

Hình 4.2. Luồng tiếp nhận, trích xuất và chuẩn hóa học liệu

### 4.2.2. Chunking giữ cấu trúc và định vị

Văn bản được chia theo SentenceSplitter và tokenizer của embedding model. Bảng dài chia theo hàng và lặp header; code giữ ranh giới; các đoạn quá ngân sách tokenizer phải được chia lại. Khi deduplicate nội dung chính xác, provenance vẫn lưu mọi lần xuất hiện để không mất trang hoặc vùng ảnh thứ hai.

Khối dữ liệu chuẩn hóa giữ định danh, loại nội dung, trang, vùng bao, đường dẫn mục, mốc thời gian và bộ trích xuất. Ảnh có dữ liệu pixel được gắn với đoạn trích neo để tạo trích dẫn, kể cả khi OCR không thu được văn bản. Caption được lưu như mô tả; tài sản ảnh chỉ được tạo khi có dữ liệu ảnh tương ứng.

### 4.2.3. Hai đường chỉ mục và trạng thái capability

Text embedding được lưu cùng chunk; ảnh có vector CLIP riêng từ pixel; bảng có asset/vector riêng cùng cấu trúc và locator. Chuẩn hóa/zero-padding vector ảnh vào cột lưu trữ riêng không đồng nghĩa biến nó thành embedding văn bản. Các truy vấn theo modality được mã hóa và lọc theo đúng model/kênh.

Mức sẵn sàng của các kênh văn bản, ảnh, bảng, thời gian và đồ thị được quản lý theo phiên bản. Kênh văn bản chỉ được công bố khi có đoạn trích và đủ embedding tương ứng. Lỗi ở kênh ảnh hoặc bảng được ghi nhận độc lập với chỉ mục văn bản hợp lệ. READY_BASIC thể hiện chỉ mục cơ bản, trong khi READY_ENRICHED phản ánh giai đoạn làm giàu đã hoàn tất theo điều kiện công bố.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/4bbee0832337dbac.png)

Hình 4.3. Luồng lập chỉ mục văn bản và asset ảnh/bảng độc lập

Chỉ mục đồ thị sử dụng vùng chuẩn bị, dấu mốc công bố và khóa đọc/ghi theo workspace. Định danh nguồn được giữ riêng cho từng tài liệu, kể cả khi nội dung văn bản trùng nhau. Sự nhất quán giữa PostgreSQL, Neo4j và kho đối tượng được quản lý bằng quy trình công bố và bù trừ theo phiên bản.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/7518d6164fe80ef4.png)

Hình 4.4. Chuẩn bị, kiểm tra và công bố chỉ mục đồ thị

### 4.2.4. Các đường nạp học liệu và kiểm soát đầu vào

Ba đường tiếp nhận cùng tạo tài liệu, phiên bản nguồn và tác vụ xử lý, nhưng khác vị trí truyền dữ liệu. Upload multipart đi qua API; presigned upload truyền tệp từ trình duyệt trực tiếp tới kho đối tượng; URL tạo tác vụ để worker lấy nội dung. Trạng thái tiếp nhận chưa đồng nghĩa nguồn đã có thể được truy hồi. Chỉ sau khi trích xuất, chia đoạn và công bố chỉ mục hợp lệ, nguồn mới tham gia kênh tìm kiếm tương ứng.

Bảng 4.2. Cơ chế tiếp nhận và xác nhận học liệu

| Đường nạp | Trình tự xử lý | Kiểm soát chính |
|---|---|---|
| Multipart | Kiểm quyền ghi → đọc tệp và tính checksum → lưu object/version/Job → đưa vào hàng đợi | Kiểu tệp, dung lượng, cấu trúc thực và trùng nội dung trong workspace |
| Presigned upload | Cấp URL cho object đích → trình duyệt tải lên → gọi xác nhận → API kiểm object → tạo Job | Xác nhận quyền ghi; đo kích thước thực, kiểm nội dung và tính checksum sau upload, không chỉ tin khai báo của trình duyệt |
| URL web | Kiểm URL công khai → tạo document/Job → worker tải và trích xuất → chuẩn hóa | Kiểm lại đích và từng chuyển hướng để giảm rủi ro SSRF; không cho URL truy cập tài nguyên nội bộ |
| YouTube | Nhận liên kết hợp lệ → worker lấy nội dung phiên âm theo đường cấu hình → lưu xuất xứ | Khả năng xử lý phụ thuộc nguồn transcript và chính sách phiên âm; không coi là nạp toàn bộ video |
| Lập chỉ mục lại | Kiểm quyền → tạo lượt xử lý từ nguồn đã lưu → thay chỉ mục theo vòng đời phiên bản | Không xóa tính truy nguyên của nguồn; lỗi làm giàu được phân biệt với lỗi chỉ mục văn bản |

Checksum SHA-256 được dùng để nhận diện nội dung trùng trong cùng workspace. Ràng buộc duy nhất ở cơ sở dữ liệu bổ sung cho bước kiểm ở dịch vụ, vì hai upload đồng thời có thể cùng vượt qua kiểm tra ban đầu. Việc tên tệp khác nhau không làm thay đổi kết luận trùng khi dữ liệu giống nhau. Đối với URL, bản ghi ban đầu chỉ mô tả nguồn đang chờ xử lý; nội dung giữ chỗ không được xem như học liệu đã trích xuất.

Tệp được giữ trong kho đối tượng bằng định danh nội bộ, còn cơ sở dữ liệu lưu chủ sở hữu, workspace, phiên bản, checksum và trạng thái. Job được lưu trước khi phát cho worker để worker đọc được tác vụ bền vững. Admission, xử lý OCR và công bố chỉ mục là các ranh giới khác nhau; vì vậy, tiến độ trên giao diện phản ánh giai đoạn chứ không chỉ kết quả của một request upload.

### 4.2.5. Phân tuyến Docling, OCR và ASR

PDF được khảo sát lớp văn bản trên một số trang theo cấu hình. Số trang có đủ ký tự và tỷ lệ trang chứa văn bản giúp phân loại digital, scanned, mixed hoặc unknown. Đây là quyết định định tuyến ban đầu, không phải phép chứng minh mọi trang đã đọc chính xác. PDF số ưu tiên Docling để lấy cấu trúc; PDF scan cần OCR trang; PDF hỗn hợp có thể giữ kết quả cấu trúc và bổ sung OCR ở những trang ít văn bản.

Docling cung cấp các khối văn bản, tiêu đề, bảng và hình khi parser hỗ trợ. Kết quả có cấu trúc được chuyển sang biểu diễn canonical thay vì dàn phẳng toàn bộ thành một chuỗi. Với ảnh nhúng, hệ thống giữ pixel hoặc vùng cắt nguồn làm asset; OCR của vùng ảnh là phần văn bản bổ sung, không thay thế hình gốc. DOCX/PPTX/XLSX được xử lý theo cấu trúc tương ứng, nên sheet, hàng/cột hoặc slide có thể trở thành locator khi parser cung cấp.

Tầng OCR hiện dùng Tesseract Best theo ngôn ngữ làm đường ưu tiên cho ảnh và chế độ scan mặc định, với PP-OCRv5 mobile dự phòng theo chính sách engine. PPStructureV3 được kích hoạt ở chế độ cấu trúc scan tùy chọn. Bộ điều phối worker có tên lớp PaddleOCREngine, nhưng tên lớp không đồng nghĩa mọi tệp đều thực sự chạy PaddleOCR; backend đã sử dụng được ghi vào metadata. Cách ghi nhận này giúp phân biệt quyết định định tuyến với engine thực thi cuối cùng.

Âm thanh được chuyển thành các đoạn phiên âm theo thời gian. Đường phiên âm được chọn theo cấu hình người dùng và chính sách dự phòng local faster-whisper. Transcript, timestamp và thông tin nguồn đi vào canonical blocks, rồi tham gia tìm kiếm văn bản và bằng chứng thời gian. Hệ thống chưa tạo chỉ mục waveform; do đó, tìm được một câu nói trong transcript khác với phân tích trực tiếp ngữ điệu hoặc âm thanh nền.

Bảng 4.3. Đầu ra chuẩn hóa và ví dụ định vị nguồn

| Loại khối | Nội dung giữ lại | Định vị khi có |
|---|---|---|
| Đoạn PDF | Văn bản, tiêu đề mục, parser và thứ tự khối | Trang và vùng bao |
| Bảng XLSX | Tên sheet, header, giá trị ô và cấu trúc hàng/cột | Sheet và khoảng ô |
| Hình hoặc ảnh trang scan | Pixel gốc, vùng cắt, OCR và mô tả có xuất xứ | Trang, bbox và asset ID |
| Transcript | Lời nói được phiên âm và phân đoạn | Thời điểm bắt đầu/kết thúc |

Chẳng hạn, một giá trị trong bảng tính được biểu diễn cùng tên sheet và vùng ô thay vì chỉ còn câu văn chứa con số. Khi bảng dài phải chia nhỏ, header được lặp để mỗi đoạn vẫn giải nghĩa được giá trị. Các đoạn có nội dung giống nhau có thể được khử trùng ở phạm vi xử lý phù hợp, nhưng danh sách vị trí xuất hiện vẫn cần giữ để mở lại đúng nguồn. Ví dụ này mô tả cách tổ chức dữ liệu, không phải một kết quả đánh giá độ chính xác parser.

### 4.2.6. Vai trò Neo4j và công bố đồ thị học liệu

Đồ thị học liệu bổ sung quan hệ thực thể cho các chỉ mục văn bản và asset. Trong đường LightRAG, nội dung nguồn được dùng để hình thành mô tả thực thể, quan hệ và liên kết tới các đoạn nguồn. Neo4j lưu cấu trúc đồ thị; PostgreSQL vẫn giữ định danh tài liệu, phiên bản và chunk làm căn cứ kiểm quyền và trích dẫn. Neo4j không thay MinIO lưu tệp gốc và cũng không thay chỉ mục vector văn bản.

Mỗi workspace có không gian đồ thị riêng. Quá trình làm giàu chuẩn bị dữ liệu trước, kiểm quan hệ với nguồn canonical và công bố theo trạng thái phiên bản cùng khóa đọc/ghi. Bản ghi công bố trong PostgreSQL là hàng rào kiểm soát: đường đọc kiểm trạng thái trước khi dùng đồ thị. Do có nhiều kho tham gia, cơ chế này là công bố có điều phối và bù trừ, không phải một giao dịch SQL duy nhất bao phủ PostgreSQL, Neo4j và object storage.

Khi tìm kiếm, hệ thống gọi đường lấy dữ liệu đồ thị có cấu trúc, không yêu cầu LightRAG viết thêm một câu trả lời hoàn chỉnh cho mỗi truy vấn. Bộ phân giải bằng chứng ánh xạ nguồn đồ thị về Chunk ID thật, kiểm workspace và tập tài liệu được chọn. Nội dung quan hệ không ánh xạ được không đủ điều kiện trở thành một citation đánh số. Nhờ vậy, một mô tả thực thể có vẻ phù hợp không tự được chuyển thành bằng chứng tài liệu hợp lệ.

## 4.3. Truy hồi đa kênh và Evidence contract

Evidence Agent nhận scope tường minh: tài liệu được chọn, toàn bộ nguồn được phép hoặc learner-only. Không suy None là không có tài liệu, vì trong hợp đồng nó có thể là tất cả nguồn. Các công cụ truy hồi hỗ trợ lexical, dense, graph và native visual/table; mỗi yêu cầu chỉ sử dụng những kênh được bộ phân tuyến lựa chọn theo ý định câu hỏi.

Ở nhánh mặc định của Evidence Agent, công cụ semantic tìm kiếm bằng vector văn bản và lexical. Nhu cầu khai thác hình ảnh, bảng hoặc kết hợp nhiều phương thức được nhận diện để chọn công cụ và bật kênh tương ứng; truy vấn quan hệ có thể bổ sung graph. Do đó, nhánh Agent hiện chưa áp dụng cơ chế tự khám phá đồng thời ảnh và bảng cho mọi câu hỏi trung tính. Khả năng hỗ trợ nhiều phương thức của hệ thống được phân biệt với chính sách lựa chọn kênh trong từng lượt chạy.

Kết quả được hợp nhất, khử trùng và xếp hạng trong ngân sách. Ảnh phù hợp có thể được đưa trực tiếp vào bước soạn câu trả lời bằng mô hình thị giác. Dấu vết thực thi lưu mã kiểm tra toàn vẹn, MIME và mô tả thay cho dữ liệu base64. Với bảng, thống kê hàng, cột và tần suất giá trị được tính từ nội dung nguồn để hỗ trợ đóng gói ngữ cảnh.

Bảng 4.4. Hợp đồng Evidence và ý nghĩa kiểm chứng

| Thành phần | Dữ liệu | Mục đích |
|---|---|---|
| Identity | Evidence ID ổn định, content_hash | Khử trùng/replay và tham chiếu từ decision |
| Scope | user/workspace/document/version | Không trộn dữ liệu ngoài quyền |
| Content | Nội dung hoặc biểu diễn asset phù hợp | Cung cấp ngữ cảnh cho draft/verification |
| Modality | text/image/table/temporal theo adapter | Biết bằng chứng đến từ biểu diễn nào |
| Locator | page, bbox, sheet/cell, timestamp khi có | Mở lại đúng vị trí nguồn |
| Provenance | tool/version/source IDs/parser | Audit và phân biệt canonical/legacy |
| Retrieval score | Điểm/kênh xếp hạng | Chọn candidate; không phải xác suất claim đúng |

Thông tin định vị cho phép mở lại nguồn, còn quan hệ hỗ trợ giữa nguồn và nhận định được xác định ở bước kiểm chứng. Sự phân tách này giúp hệ thống kiểm tra cả tính hợp lệ của trích dẫn lẫn mức phù hợp của nội dung được dẫn.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/fa840dc533a19277.png)

Hình 4.5. Truy hồi đa kênh, trích dẫn và kiểm chất lượng trong Standard RAG

### 4.3.1. Phân biệt các tầng phân tuyến và phạm vi tìm kiếm

Hệ thống có ba quyết định dễ bị nhầm lẫn. Complexity Router chọn đường thực thi Fast, Standard RAG hoặc Multi-Agent. Bộ điều phối RAG pattern chọn cách xử lý bằng chứng ở đường Standard RAG. Auto Model Router chọn model và tài khoản gọi API. Chúng có đầu vào, mục tiêu và điểm số riêng; chọn một model mạnh hơn không đồng nghĩa đã chọn đúng nguồn hoặc đã chạy kiểm chứng claim.

Trong Standard RAG thông thường, kế hoạch pattern được lập trước truy hồi. Sau đó, kết quả tìm kiếm được chuẩn hóa thành EvidenceBundle để các pattern dùng lại. Nhánh tool trả về ngữ cảnh tài liệu chính xác có thể bỏ qua bước lập kế hoạch và truy hồi lặp nhằm giữ nguyên bằng chứng của tool. Đường P3 có kế hoạch DAG, Evidence Agent và Critic riêng; không mặc nhiên chạy toàn bộ bộ điều phối chín pattern rồi tiếp tục chạy P3.

Scope được xác định trước khi tìm kiếm. Workspace và tài liệu được lọc tại truy vấn; danh sách kết quả còn được kiểm lại trước đóng gói ngữ cảnh. Chat sử dụng một luồng kết hợp học liệu và AI. Giao diện chặn gửi khi danh mục được chọn không có tài liệu; đối với lời gọi API trực tiếp, document_ids rỗng hoặc không được truyền được chuẩn hóa thành phạm vi tài liệu được phép trong workspace. Danh sách có ID cụ thể tiếp tục giới hạn truy hồi vào các nguồn hợp lệ đó. Trong hợp đồng Agent, learner-only là phạm vi tường minh, không được suy ra chỉ vì document_ids có giá trị None.

### 4.3.2. Các kênh truy hồi và ý nghĩa điểm ban đầu

Bảng 4.5. Kênh truy hồi và loại tín hiệu xếp hạng

| Kênh | Cách tìm ứng viên | Ý nghĩa và giới hạn |
|---|---|---|
| Dense text | Mã hóa câu hỏi bằng text embedding; pgvector so khoảng cách cosine với chunk | Tìm tương đồng ngữ nghĩa; phụ thuộc model và biểu diễn nguồn |
| Lexical | PostgreSQL Full Text Search dùng chỉ mục GIN và truy vấn từ vựng | Phù hợp tên riêng, thuật ngữ, mã; điểm ts_rank_cd không cùng thang với cosine |
| Graph | Lấy thực thể/quan hệ và nguồn từ LightRAG/Neo4j; phân giải về chunk | Bổ sung quan hệ nhiều nguồn; chỉ citation có neo canonical mới được công bố |
| Visual | Mã hóa câu hỏi và pixel asset bằng CLIP trong không gian tương thích | Có thể tìm ảnh không có OCR; không bảo đảm hiểu mọi chi tiết của ảnh |
| Table | Tìm asset bảng theo biểu diễn và cấu trúc, giữ liên kết chunk cha | Hỗ trợ locator sheet/ô và thông tin hàng/cột; không tự chứng minh suy luận số học |
| Temporal text | Tìm đoạn transcript có timestamp | Bằng chứng từ phiên âm, không phải embedding âm thanh/video liên tục |

Với vector văn bản, một dạng điểm là 1 trừ khoảng cách cosine. Với lexical backend mặc định, source hiện dùng PostgreSQL FTS; tên trường bm25_score vẫn còn để tương thích hợp đồng, không có nghĩa đường mặc định đang tokenize và quét BM25 toàn kho bằng Python. Bộ BM25 trong tiến trình chỉ thuộc đường fallback hoặc cấu hình tương ứng. Các raw score được giữ cùng thông tin kênh để tránh diễn giải sai khi tổng hợp.

Graph có thể chạy song song với tìm kiếm văn bản vì dùng kết nối riêng. Vector và lexical chia sẻ một SQLAlchemy session nên được thực thi tuần tự ở tầng retriever, không chạy hai thao tác đồng thời trên cùng session. Các kênh asset được bật theo cấu hình và khả năng nguồn. Lỗi một kênh có thể ghi trạng thái degraded trong khi những kênh còn lại vẫn cung cấp bằng chứng hợp lệ.

### 4.3.3. Hợp nhất thứ hạng bằng RRF

Điểm cosine, điểm FTS và điểm đồ thị có phân phối khác nhau. Thay vì cộng trực tiếp các raw score, hệ thống mặc định dùng Reciprocal Rank Fusion có trọng số. Mỗi kênh đóng góp theo thứ hạng của ứng viên trong chính danh sách đó; ứng viên vắng ở một kênh không nhận đóng góp từ kênh ấy.

RRF(d) = Σ_j w_j / (60 + rank_j(d))

Trong công thức, rank_j(d) bắt đầu từ 1, w_j là trọng số của kênh j và 60 là hằng số làm mượt, không phải số lượng kết quả top-k. Giá trị mặc định trong source cho graph/vector/lexical lần lượt là 0,4/0,4/0,2; visual và table mỗi kênh 0,3 khi hoạt động. Đây là trọng số cấu hình, không phải chất lượng model đã được benchmark, cũng không bắt buộc tổng mọi trọng số bằng 1 khi số kênh thay đổi.

Ví dụ minh họa với hai ứng viên: A đứng thứ 1 ở vector và thứ 2 ở lexical; B đứng thứ 2 ở vector và thứ 1 ở lexical. Khi chỉ xét hai kênh với trọng số 0,4 và 0,2, điểm A bằng 0,4/61 + 0,2/62, xấp xỉ 0,009783; điểm B bằng 0,4/62 + 0,2/61, xấp xỉ 0,009730. A đứng trên B dù cả hai giá trị đều nhỏ. Con số 0,009783 không có nghĩa xác suất câu trả lời đúng là 0,9783%.

Khử trùng gắn với định danh chunk hoặc asset và nguồn gốc. Ảnh/bảng giữ asset ID cùng neo chunk cha để không mất modality khi hợp nhất; citation cuối vẫn cần một quan hệ nguồn hợp lệ. Chính sách của từng caller quyết định việc gom nhiều kết quả cùng chunk và bảo toàn danh sách provenance.

### 4.3.4. Candidate pool, top-k và rerank

Top-k là số bằng chứng dự kiến giữ ở tầng đang xét; không phải số lần gọi LLM và không phải số tài liệu đã đọc toàn bộ. Đường Chat giới hạn requested_top_k trong 1–20, mặc định 5, rồi yêu cầu tập ứng viên rộng hơn để không cắt mất đoạn phù hợp trước khi xếp hạng lại.

candidate_k = min(60, max(20, 3 × requested_top_k))

Đây là số Chat yêu cầu từ HybridRetriever. Bên trong retriever, pool mỗi kênh được mở rộng tiếp theo công thức min(60, max(20, 5 × top_k của retriever)). Vì vậy, với requested_top_k = 5, Chat yêu cầu 20 kết quả hợp nhất, còn một kênh có thể tìm tới 60 ứng viên trước hợp nhất. Số thực thu được còn phụ thuộc dữ liệu và kênh được bật; không phải mọi request đều có đúng 20 hoặc 60 kết quả.

Sau bước pattern, hệ thống lọc nguồn đủ liên quan và có Chunk ID tồn tại. Pool đưa vào cross-encoder được giới hạn theo cấu hình và requested_top_k; trước đó có bước hạn chế nhiều đoạn lặp từ một tài liệu che mất tài liệu khác. Source mặc định giới hạn cơ sở là 8, mở rộng tới ít nhất min(20, 2 × requested_top_k) nếu đủ ứng viên. Khi top-k bằng 5 và có đủ nguồn, pool rerank thường tới 10 thay vì luôn là 20.

Cross-encoder nhận trực tiếp cặp câu hỏi–đoạn trích, dự đoán điểm phù hợp rồi sắp lại pool. Cấu hình mặc định sử dụng cross-encoder/mmarco-mMiniLMv2-L12-H384-v1; raw logit được chuyển bằng sigmoid để tạo rerank_score. Model tải từ cache local theo mặc định, suy luận được chuyển khỏi event loop; timeout mặc định của bước gọi ở Chat là 15 giây. Nếu thiếu model, lỗi suy luận hoặc timeout, hệ thống giữ thứ tự hợp nhất làm phương án giảm cấp có ghi nhận.

rerank_score = 1 / (1 + exp(−logit))

Cross-encoder và bi-encoder thực hiện hai vai trò khác nhau: embedding được lập trước để tìm nhanh trên kho; cross-encoder chỉ chấm pool nhỏ sau truy hồi. Đường tool-context giữ thứ tự bằng chứng của tool, còn truy vấn nhắm trực tiếp bảng nguồn có thể giữ thứ tự native table và chọn đa dạng nguồn thay cho generic text rerank. Do đó, không phải mọi câu hỏi đều đi qua cross-encoder.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/972ee06267f3f35a.png)

Hình 4.6. Từ truy vấn đến tập bằng chứng top-k và câu trả lời có nguồn

### 4.3.5. Chuẩn hóa điểm, kiểm nguồn và phục hồi khi bằng chứng yếu

Đường Chat phân biệt raw_score, retrieval_score, rerank_score và relevance_score đã chuẩn hóa. Với điểm RRF nhỏ, hệ thống có thể chia cho điểm lớn nhất của tập để biểu diễn độ liên quan tương đối. Sau cross-encoder, một số tập truy vấn ghép hoặc đa ngôn ngữ được hiệu chỉnh tương đối khi thỏa điều kiện về điểm tuyệt đối hoặc độ trùng từ vựng; ngưỡng không được diễn giải như xác suất được hiệu chuẩn. Việc giữ dấu vết nguồn điểm cho phép phân tích vì sao một đoạn được giữ hoặc loại.

Mức lọc 0,30 được áp dụng trên thang relevance của đường Chat tương ứng, không lấy trực tiếp raw RRF 0,01 đem so với 0,30. Trước khi đánh số nguồn, hệ thống truy vấn lại Chunk ID thực; zero UUID hoặc định danh đồ thị không khớp không thể trở thành khóa ngoại Citation. Sau rerank và mở rộng ngữ cảnh lân cận, danh sách được kiểm lại. Khi nguồn chưa đủ, hệ thống phân biệt kết luận được học liệu hỗ trợ với kiến thức AI bổ sung; kiến thức bổ sung không được gắn citation giả hoặc trình bày như bằng chứng đã kiểm chứng trong kho. Nhánh P3 tiếp tục áp dụng chốt kiểm chứng trước khi công bố kết quả đầy đủ, từng phần hoặc từ chối.

Khi truy hồi rỗng hoặc yếu, Chat dùng một deadline chung mặc định 60 giây: có thể thử lại câu gốc nếu câu tìm kiếm đã được ngữ cảnh hóa, sau đó thực hiện tối đa một lần viết lại step-back có giới hạn 5 giây và truy hồi bằng thời gian còn lại. Graph có ngân sách riêng trong deadline chung; nếu giảm cấp, vector/lexical vẫn có thể phục vụ lượt hiện tại. Nhánh này khác vòng retrieve_more của P3, vốn do kết quả kiểm chứng và ngân sách Agent quyết định.

Sau cùng, nguồn được gán display_index cho prompt. Nội dung sinh chỉ được tham chiếu những nguồn đã cung cấp; khi lưu và hiển thị, hệ thống giữ danh tính nguồn và chỉ công bố các nguồn thực sự được dẫn. Một tập top-k tốt vẫn chỉ là tập đoạn được chọn, không đủ để kết luận đã kiểm hết tài liệu hoặc chứng minh một thông tin hoàn toàn không tồn tại trong kho.

### 4.3.6. Điều phối chín RAG pattern theo bằng chứng

QueryAnalyzer phân tích miền câu hỏi, độ phức tạp và yêu cầu về chính xác, tốc độ, chi phí hoặc ngữ cảnh hội thoại. SmartRouter thử tổ hợp định nghĩa sẵn, áp dụng luật, xếp hạng heuristic và mặc định chọn tối đa hai pattern. Nếu độ tin cậy định tuyến dưới 0,6, đường evidence-first dùng adaptive_rag dự phòng. Các prior về độ chính xác, chi phí và latency trong registry là tham số điều phối, không phải kết quả nghiên cứu đã đo cho mỗi câu hỏi.

Kế hoạch RAGExecutionPlan bất biến được lập trước truy hồi. Khi có EvidenceBundle, PatternOrchestrator thực hiện các processor theo chiến lược được chọn; đầu ra là PatternResult chứa danh sách chunk, nội dung rút gọn, cờ và metadata. Không processor nào của đường evidence-first được tự truy hồi, gọi LLM hoặc trả lời người dùng. Số truy hồi và thời gian của toàn bước được lưu để phân biệt tối ưu bằng chứng với một pipeline sinh đáp án mới.

Bảng 4.6. Chín pattern và hành vi thực thi trong chế độ evidence-first

| Pattern | Vai trò | Hành vi trong source hiện hành |
|---|---|---|
| adaptive_rag | Phương án nền theo đặc trưng câu hỏi | Ghi độ sâu standard/deep, số bằng chứng và confidence của router; không tự mở một lượt truy hồi |
| corrective_rag | Nhận diện bằng chứng yếu | Đánh dấu weak_evidence và nhu cầu truy hồi bổ sung khi rỗng hoặc top score dưới 0,3; processor không tự thực hiện retry |
| self_rag | Định hướng tự kiểm | Trả verification_required và ghi việc kiểm sau sinh; không dùng reflection token của model Self-RAG gốc |
| corag | Chọn bằng chứng theo ngân sách | Ưu tiên score chia độ dài lũy thừa 0,2, chọn chunk trong ngân sách từ xấp xỉ của kế hoạch |
| semantic_highlight | Rút gọn đoạn dài | Chọn tối đa năm câu theo độ trùng token truy vấn và giữ thứ tự gốc; đây là heuristic lexical, không phải một model semantic mới |
| speculative_rag | Thông tin định hướng độ trễ | Ghi hint latency_optimized; không tạo nhiều draft song song trong processor này |
| code_rag | Ưu tiên đoạn liên quan mã | Chọn tối đa tám chunk có marker mã hoặc token liên quan, sắp theo điểm có sẵn; không biên dịch hay chạy mã |
| coral | Ngữ cảnh hội thoại | Ghi tham chiếu đã được xử lý qua context; Chat có bước dùng lượt trước để làm rõ câu hỏi tiếp nối |
| reveal | Nhận diện bằng chứng đa phương thức | Ghi số bằng chứng và metadata; truy hồi pixel/bảng thực tế thuộc các dịch vụ modality, không được thực hiện trong processor |

Các tên pattern biểu thị sự vận dụng nguyên tắc trong kiến trúc, không đồng nghĩa tái lập toàn bộ thuật toán từ bài báo mang tên tương tự. Một số pattern tác động trực tiếp tới lựa chọn/rút gọn chunk; các pattern khác chỉ cung cấp cờ và metadata. Trong đường hiện hành, không suy rằng mọi cờ đều tự kích hoạt một bước mới: retry truy hồi nằm trong fallback ladder, còn kiểm chất lượng nằm ở giai đoạn sau sinh.

Khi hợp nhất kết quả processor, tập chunk được chọn và nội dung rút gọn được áp dụng lên bundle gốc; thông tin định vị vẫn giữ theo chunk. Nếu bước xử lý lỗi hoặc quá thời gian, Chat có thể giữ bằng chứng chưa sửa và ghi degraded. Đường legacy vẫn có cấu hình riêng với các service cũ; mô tả chín processor ở đây dành cho chế độ evidence_first mặc định, không khái quát mọi nhánh legacy.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8cc0d2f240e38bce.png)

Hình 4.7. Kế hoạch pattern và xử lý chung một tập bằng chứng ở Standard RAG

### 4.3.7. Phân biệt điểm nguồn, kiểm chứng và độ tin cậy

Bảng 4.7. Các loại điểm trong vòng đời câu trả lời

| Loại điểm | Thời điểm sử dụng | Không được suy ra |
|---|---|---|
| Cosine/FTS/graph/native | Tìm ứng viên theo từng kênh | Không phải xác suất nhận định đúng |
| RRF | Hợp nhất các danh sách thứ hạng | Không phải phần trăm chất lượng tài liệu |
| Rerank/relevance | Sắp và lọc nguồn trước prompt | Không thay kiểm chứng suy luận hoặc số học |
| Faithfulness/grounding/fact check | Kiểm câu trả lời Standard RAG sau sinh | Chỉ số proxy không tương đương kết quả benchmark hoặc nhãn chuyên gia |
| Composite confidence | Tổng hợp tín hiệu vận hành theo chính sách | Không phải xác suất đúng đã hiệu chuẩn trên mọi miền |
| Critic claim verdict | Kiểm nhận định và citation ở P1–P3 | Không bảo đảm không có false positive/false negative |
| Learner confidence/mastery | Quyết định có đủ quan sát cá nhân hay chưa | Không đồng nhất với điểm truy hồi hoặc chất lượng model |

ConfidenceScorer ở đường Standard RAG mặc định lấy 0,4 cho tín hiệu không bịa đặt, 0,3 cho relevance và 0,3 cho safety. Điểm nền còn chịu phạt fact check tối đa 0,15, cộng nhỏ khi grounding trên 0,8 và có thể phạt vượt latency budget tới 0,1; nếu caller truyền pattern confidence thì được phối hợp riêng. Giá trị cuối được giới hạn trong 0–1. Đây là công thức heuristic phục vụ trạng thái và chính sách, không thay phép đo precision/recall của bộ kiểm chứng.

Ở Standard RAG, kiểm secrets/PII trong khi stream là kiểm an toàn nhẹ. Hallucination, grounding và số liệu cần xem câu trả lời đầy đủ; khi faithfulness thấp, nhánh Hybrid có thể sửa draft trên cùng bằng chứng với giới hạn thời gian rồi kiểm lại. Nó không tự trở thành vòng truy hồi mới chỉ vì tên bước là Self-RAG. Ở P3, Critic kiểm từng claim; retrieve_more hoặc revise là hành động có ngân sách trước chốt công bố full, partial hoặc refused.

## 4.4. Phân tuyến thực thi và chính sách Chat

Chat là điểm tương tác thống nhất, tiếp nhận câu hỏi, lựa chọn học liệu, mô hình và ảnh đính kèm. Máy chủ xác thực phiên, kiểm quyền không gian làm việc và hội thoại, sau đó giành quyền xử lý lượt ghi. Cơ chế chống trùng bảo vệ thao tác gửi lại do mạng, còn khóa hội thoại ngăn hai thao tác gửi hoặc chỉnh sửa cùng thay đổi một nhánh tại cùng thời điểm.

Phân tuyến thực thi và lựa chọn mô hình là hai quyết định khác nhau. Bộ phân tuyến xác định yêu cầu cần hội thoại thông thường, truy hồi một bước hay quy trình nhiều bước. Bộ quản lý mô hình xác định nhà cung cấp, tài khoản và mô hình được phép gọi. Người dùng chọn một Agent hoặc một nhóm thì yêu cầu được chuyển đến bộ thực thi tác tử độc lập, thay vì ép đi qua đồ thị quy trình cố định của Chat.

Bảng 4.8. Các đường thực thi và trách nhiệm chính

| Đường xử lý | Điều kiện sử dụng | Cơ chế chính | Điều kiện công bố |
|---|---|---|---|
| Hội thoại thông thường | Xã giao, tư vấn chung hoặc tác vụ trực tiếp phù hợp | Ngữ cảnh hội thoại và công cụ được phép | An toàn đầu ra; không gán nguồn học liệu giả |
| Hỏi đáp theo học liệu | Cần dữ kiện trong nguồn có quyền | Truy hồi, soạn đáp án, kiểm bằng chứng và trích dẫn | Nhận định phù hợp bằng chứng; nêu phần chưa xác định |
| Quy trình nhiều bước | Cần tổng hợp, kiểm tra hoặc quyết định học tập có điều kiện | Kế hoạch có kiểu và đồ thị phụ thuộc hữu hạn | Kết quả các bước hợp lệ và kiểm chứng trước công bố |
| Agent riêng hoặc nhóm | Hội thoại đã gắn tác tử theo cấu hình | Vòng lặp lựa chọn hành động của từng tác tử | Quyền, bằng chứng, ngân sách và trạng thái chung còn hợp lệ |

Ngữ cảnh và bằng chứng được quản lý riêng. Lịch sử, tóm tắt và ký ức giúp giải nghĩa yêu cầu nhưng không mặc nhiên chứng minh dữ kiện về học liệu. Các đoạn trích, bảng và ảnh dùng làm căn cứ phải giữ định danh nguồn cùng vị trí. Khi yêu cầu vừa có dữ kiện xác minh được vừa có phần chưa đủ nguồn, hệ thống giữ phần được hỗ trợ và nêu giới hạn cụ thể, thay vì suy đoán dữ kiện còn thiếu.

Nội dung truyền theo luồng được phân biệt với kết quả đã lưu. Giao diện có thể hiển thị tiến trình hoặc bản nháp, nhưng trạng thái cuối cần dựa trên sự kiện xác nhận và lịch sử máy chủ. Sau tải lại, kết quả được dựng từ dữ liệu đã lưu. Thông báo hết ngân sách không được trình bày như một đáp án hoàn tất nhiệm vụ.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8b3e945d4de8abdd.png)

Hình 4.8. Luồng tiếp nhận, phân tuyến và công bố kết quả Chat

## 4.5. Bốn vai trò xử lý trong quy trình hỏi đáp

Bốn vai trò dưới đây là các trách nhiệm logic của workflow nhiều bước trong Chat. Chúng không phải danh sách cố định các thành viên trong nhóm do người dùng tạo. Agent riêng và Agent Team sử dụng bộ thực thi độc lập mô tả ở Mục 4.14; các dịch vụ bằng chứng và kiểm chứng được tái sử dụng theo quyền của từng tác tử.

### 4.5.1. CoordinatorAgent

Tác tử điều phối tạo kế hoạch gồm loại tác vụ, quan hệ phụ thuộc, công cụ và giới hạn thực thi. Kế hoạch được xây dựng bằng logic có cấu trúc trên tập hành động cho phép. Sau khi thu thập đủ kết quả, tác tử sử dụng mô hình ngôn ngữ để soạn câu trả lời từ bằng chứng đã đánh số và quyết định học tập có cấu trúc.

### 4.5.2. MultimodalEvidenceAgent

Tác tử bằng chứng chọn bộ chuyển đổi và công cụ theo mục tiêu, thu thập kết quả rồi chuẩn hóa thông tin xuất xứ. Khi có yêu cầu truy hồi bổ sung, truy vấn tập trung vào những nhận định còn thiếu căn cứ. Mỗi lời gọi công cụ tiếp tục chịu kiểm soát quyền tại bộ chuyển đổi tương ứng.

### 4.5.3. LearningDecisionAgent

Tác tử quyết định học tập đọc hồ sơ, nhận diện nhu cầu cá nhân hóa và lựa chọn chẩn đoán hoặc xếp hạng hành động. Nhánh này được kích hoạt có điều kiện trong P2/P3 khi yêu cầu cần trạng thái người học. Đối với yêu cầu kết hợp học liệu và hồ sơ, lỗi thời gian ở nhánh cá nhân được ghi nhận riêng để giữ phần phân tích tài liệu hợp lệ. Với yêu cầu chỉ dựa vào hồ sơ, lỗi dữ liệu dẫn đến kết quả chưa đủ căn cứ.

### 4.5.4. CriticVerificationAgent

Critic kiểm các atomic item, hợp đồng citation và learning decision policy. Kết quả phải parse theo typed VerificationResult; một verdict supported không có Evidence ID hợp lệ vẫn không đủ để phát hành. Nội dung khuyến nghị được gắn nhãn không thay cho một factual claim cần bằng chứng.

Bảng 4.9. Vai trò quyết định và giới hạn của các thành phần

| Thành phần | Quyết định trong quy trình | Phạm vi thực hiện |
|---|---|---|
| Coordinator | Lập kế hoạch, soạn và sửa câu trả lời | Tập hành động được đăng ký và cấp quyền |
| Evidence | Chọn công cụ/kênh, hợp nhất bằng chứng | Cung cấp dữ liệu cho bước sinh và kiểm chứng |
| Learning Decision | Chẩn đoán hoặc xếp hạng hành động | Quan sát đủ độ tin cậy và đúng chủ đề |
| Critic | Chấp nhận, sửa, truy hồi thêm hoặc từ chối | Nhận định, trích dẫn và chính sách quyết định |
| OCR/ASR/embedding/rerank/TTS | Xử lý chuyên biệt theo hợp đồng | Công cụ và dịch vụ được tác tử sử dụng |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8dbea796f3463bc1.png)

Hình 4.9. Các lớp chọn lọc và hợp đồng dữ liệu của workflow P0–P3

## 4.6. Typed DAG, scheduler và ngân sách

P0 kết hợp tác tử điều phối và bằng chứng với kiểm tra trích dẫn; P1 bổ sung Critic; P2 bổ sung quyết định học tập khi cần. P3 là bộ thực thi mặc định của nhánh đa tác tử, gồm đăng ký năng lực, kế hoạch có kiểu, lập lịch theo phụ thuộc và phục hồi có giới hạn. Bốn cấu hình này phục vụ khảo sát tác động của từng cơ chế trong kiến trúc đề xuất.

PlanValidator kiểm khóa step duy nhất, dependency tồn tại, chu trình, capability, tool được phép, risk, timeout và độ rộng song song. DagScheduler sử dụng các level đã xác thực; chỉ claim task khi các dependency đã hoàn tất. Khi có learner độc lập, Evidence và Learner có thể chạy song song; Draft đợi cả hai nhánh hợp lệ; Critic chỉ chạy sau Draft.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/b25bc797c4ecfccb.png)

Hình 4.10. P3: xác thực kế hoạch và thu thập bằng chứng theo dependency

Ngân sách được tổng hợp từ cấu hình hệ thống và tham số yêu cầu trong miền hợp lệ. Cấu hình mặc định cho phép 8 bước, 1 lần lập lại kế hoạch, 8 lần gọi công cụ, 64.000 token đầu vào, 10.000 token đầu ra và thời hạn 240 giây. Ngân sách áp dụng cho từng lượt chạy được lưu cùng thông tin thực thi để theo dõi mức tiêu thụ.

Mỗi lần draft, verify hoặc tool cần trừ vào ngân sách chung. Có tool timeout, deadline toàn run và giới hạn retry. Tối ưu chạy song song chỉ áp dụng ở bước độc lập; không chạy Critic song song với một draft chưa hoàn tất rồi dùng verdict cũ cho nội dung mới.

## 4.7. Kiểm chứng và phát hành câu trả lời từng phần

Quy trình đánh số bằng chứng trước khi sinh bản nháp. Critic phân loại nhận định, kiểm nguồn và lựa chọn hành động tiếp theo. Với retrieve_more, tác tử thu thập bổ sung nguồn tập trung; với revise, tác tử điều phối sửa nội dung bằng bằng chứng hiện có. Bản nháp sau sửa được kiểm lại trong ngân sách còn lại. Khi hết ngân sách, hệ thống chuyển sang phát hành phần hợp lệ hoặc từ chối có phạm vi.

Một partial answer chỉ hợp lệ nếu các factual claim còn phát hành đều có căn cứ, citation khớp claim và cấu trúc câu trả lời không bị cắt hỏng. Hàng bảng không đủ bằng chứng được xử lý theo policy; không flatten một bảng cắt dở thành văn xuôi rồi coi là đầy đủ. Những phần không thể xác định cần được nói cụ thể: thiếu dữ liệu learner, thiếu nguồn thứ hai hoặc chưa có locator yêu cầu.

Nếu lần verification đầu tiên lỗi provider/parser, hệ thống fail-closed. Khi đã có một phần an toàn và lần tái kiểm sau lỗi kỹ thuật, workflow có cơ chế khôi phục đúng draft/evidence/verdict an toàn gần nhất trong điều kiện cho phép; không tùy tiện tái sử dụng verdict cho câu trả lời khác. Controlled refusal khác failed: một bên là không thể kết luận trong policy, bên kia là lỗi thực thi.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8eefe038d6acb221.png)

Hình 4.11. Kiểm chứng claim, sửa có giới hạn và phát hành full/partial/refusal

## 4.8. Thuật toán quyết định học tập cá nhân

### 4.8.1. Nguồn quan sát và làm trơn hồ sơ

LearnerProfileService tổng hợp mastery và observation chuẩn hóa, đồng thời hỗ trợ dữ liệu quiz/flashcard cũ trong phạm vi người dùng và workspace. Những nguồn đã được chuẩn hóa chỉ được tính một lần. Quan sát quiz mới lưu đáp án và điểm máy chủ; flashcard giữ loại tín hiệu tự đánh giá để phân biệt xuất xứ.

Với n quan sát có điểm trung bình chuẩn hóa s̄, ước lượng làm trơn được tính như sau:

m = (n × s̄ + 1) / (n + 2)

Công thức sử dụng tiên nghiệm Beta(1,1), làm giảm ảnh hưởng của số quan sát ít. Giá trị này biểu diễn ước lượng trạng thái học từ điểm đã có; mức tin cậy và nguồn quan sát được giữ riêng để giải thích quyết định.

### 4.8.2. Điều kiện cá nhân hóa và xếp hạng

Ranker v11 yêu cầu ít nhất hai quan sát có nguồn, độ tin cậy của khái niệm liên quan và toàn hồ sơ từ 0,4, đồng thời chủ đề phù hợp với mục tiêu. Khi chưa đạt điều kiện, hệ thống chuyển sang diagnostic v9. Các ngưỡng được cấu hình theo chính sách hiện hành và tiếp tục được đánh giá trong quá trình thực nghiệm.

Trong các khái niệm hợp lệ, độ ưu tiên được tính theo công thức:

priority(c) = min(1, 0,65 × (1 − mastery_c) + 0,20 × (1 − confidence_c) + 0,15 × due_c)

due_c bằng 1 nếu đến hạn ôn, ngược lại bằng 0. Hành động ưu tiên review_flashcards khi đến hạn; nếu chưa đến hạn, mastery dưới 0,55 chọn review_concept, còn lại practice_quiz. Khó khăn được chia foundation/standard/advanced theo ngưỡng source. Khi người dùng yêu cầu rõ study plan, action kế hoạch được tạo với approval_required.

Thời lượng được chọn theo giới hạn nhỏ nhất giữa yêu cầu và mục tiêu, trong miền cho phép. Độ tin cậy quyết định kết hợp thông tin từ hồ sơ và khái niệm; lợi ích kỳ vọng được tính bằng hàm cấu hình. Các đại lượng này là chỉ số kinh nghiệm phục vụ xếp hạng và giải thích hành động.

### 4.8.3. Provenance của quyết định và phê duyệt

![Sơ đồ hoặc giao diện minh họa](assets/report_media/e995d63e962fd93d.png)

Hình 4.12. Vòng lặp từ quan sát học tập đến chẩn đoán hoặc quyết định được kiểm chứng

Định danh quiz và observation được giữ trong thông tin xuất xứ; danh sách evidence_ids của hành động tham chiếu các bằng chứng thuộc lượt chạy. Khi hợp nhất hoặc truy hồi bổ sung, bằng chứng cho quyết định được duy trì cùng bằng chứng học liệu. Critic kiểm tra các liên kết trước khi công bố đề xuất.

Sau khi kết quả vượt qua kiểm chứng, hệ thống lưu đồng bộ quyết định, đề xuất và yêu cầu phê duyệt. Chủ lượt chạy chấp thuận để tạo Study Job bằng khóa chống lặp; từ chối giữ nguyên trạng thái không tạo tác vụ. Trạng thái phê duyệt và tiến độ thực hiện kế hoạch được quản lý tách biệt.

## 4.9. Bộ nhớ được xác nhận và phân biệt với learner state

Rolling summary giữ mạch hội thoại; Memori lưu fact, preferences và graph cá nhân. Extraction nền chỉ tạo pending fact, không đưa ứng viên chưa duyệt vào recall hoặc graph dùng cho sản phẩm. Khi người dùng chấp thuận mới tạo fact và enrichment. Sửa/xóa phải làm mất hiệu lực cache, kể cả conversation chung do người khác tạo.

Learner state được tạo từ quan sát đánh giá có nguồn; Memori có thể cung cấp mục tiêu/tùy chọn đã xác nhận nhưng không được tự thay một bài kiểm tra. Chat thống nhất kết hợp ngữ cảnh cá nhân với học liệu theo phạm vi của người gửi; lịch sử và bộ nhớ không tự trở thành bằng chứng đánh giá năng lực. Thiết kế này tránh đánh đồng “tôi nghĩ mình yếu toán” với một kết quả đo năng lực.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/3ea3171c81635bc3.png)

Hình 4.13. Bộ nhớ cá nhân: duyệt ứng viên, recall và đồng bộ graph

### 4.9.1. Các lớp ngữ cảnh và loại bộ nhớ

Bảng 4.10. Phân biệt các lớp ngữ cảnh của người sử dụng

| Lớp | Dữ liệu | Vai trò |
|---|---|---|
| Lịch sử gần | Các message của cuộc hội thoại | Giữ lượt trao đổi và đối tượng đang được nói tới |
| Rolling summary | Tóm tắt các phần hội thoại cũ | Giảm độ dài prompt, không tạo nguồn factual mới |
| Memori fact | Nội dung người dùng thêm hoặc ứng viên đã duyệt | Ghi nhớ mục tiêu, thông tin và tùy chọn bền vững |
| Preferences/attributes | Các trường tùy chọn và thuộc tính theo chủ thể | Bổ sung cách diễn đạt và điều kiện cá nhân hóa |
| Notebook | Ghi chú cá nhân hoặc sản phẩm học đã lưu | Nội dung do người dùng quản lý; phân biệt với fact tự trích xuất |
| Learner state | Quan sát quiz, luyện tập và mastery | Căn cứ đánh giá trạng thái học; không tự suy từ một câu tự nhận xét |

Memori định danh chủ thể bằng người dùng đã xác thực và workspace hiện hành. Conversation dùng chung không chuyển quyền sở hữu bộ nhớ sang người tạo hội thoại. Chat đọc bộ nhớ của người gửi; một số API quản trị Memori có ngoại lệ ADMIN đã nêu tại Mục 3.3.1, không được suy thành quyền bỏ qua mọi owner ACL của Agent hoặc learner.

### 4.9.2. Từ tín hiệu hội thoại đến fact được xác nhận

Sau câu trả lời thành công, bộ điều phối kiểm lượt người dùng có tín hiệu cần nhớ lâu dài hay không, chẳng hạn mục tiêu, thói quen hoặc sở thích. Nếu không có, hệ thống bỏ qua lời gọi trích xuất. Các lượt bị chặn bởi guardrail/PII không được dùng để tạo tác vụ AI nền từ nội dung gốc.

Worker trích xuất dùng phạm vi provider của chính người gửi và cửa sổ thông điệp được xác định. Hash cửa sổ cùng khóa advisory hạn chế trích xuất lặp khi retry. Đầu ra được chuẩn hóa thành ứng viên MemoriPendingFact, kèm cuộc hội thoại, ngôn ngữ và content hash; khóa duy nhất theo chủ thể/nội dung ngăn tạo trùng. Việc model trích xuất một câu không đủ để câu ấy được dùng trong recall.

Người dùng xem và chấp thuận hoặc từ chối ứng viên. Khi chấp thuận, dịch vụ khóa bản ghi, tạo fact với nguồn conversation và xóa ứng viên trong cùng giao dịch áp dụng. Enrichment được hoãn để xử lý nền sau lưu: tạo embedding, trích quan hệ và gắn bằng chứng graph với fact. Khi từ chối, ứng viên được xóa mà không đưa vào chỉ mục. Fact do người dùng tự nhập và notebook có luồng quản lý riêng, không nhất thiết phải đi qua hàng đợi trích xuất hội thoại.

Enrichment chỉ cập nhật vector khi số embedding khớp số fact yêu cầu. Thao tác thêm fact được lưu không đồng nghĩa embedding/graph đã xong ngay; trạng thái và lần thử lại cần được phân biệt. Điều này tránh coi thành công của thao tác lưu bộ nhớ là bảo đảm một lượt recall tức thời sẽ sử dụng đầy đủ tất cả kênh.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/84ed58d2489cc93c.png)

Hình 4.14. Trích xuất, duyệt và làm giàu fact cá nhân từ hội thoại

### 4.9.3. Truy hồi và xếp hạng fact cá nhân

MemoriRecall lấy các fact thuộc đúng entity/workspace có embedding và loại bộ nhớ phù hợp. Câu hỏi được mã hóa bằng embedding tương thích. Các vector được chuẩn hóa và tìm bằng FAISS IndexFlatIP; khi không có FAISS có đường NumPy cosine dự phòng. Đây là tìm kiếm trong tập fact đã lọc của chủ thể, khác với pgvector/FTS tìm học liệu toàn workspace.

Các ứng viên được bổ sung điểm trùng từ vựng để phân biệt câu gần nghĩa nhưng khác từ khóa. Tầng tìm kiếm sử dụng công thức nền sau khi có cả hai tín hiệu:

S_memory = 0,85 × cosine + 0,15 × lexical_overlap

S_memory được điều chỉnh bằng độ cũ, lần truy cập gần, độ trùng ngữ cảnh và importance. Ở cấu hình mặc định của bộ recall, fact quá 30 ngày chịu hệ số 0,5 mũ tuổi/30; fact được truy cập trong bảy ngày có thể tăng 1,2 lần. Hệ số ngữ cảnh tăng theo tỷ lệ token trùng và importance bổ sung trọng số trong khoảng do công thức quy định. Các hệ số dùng để ưu tiên, không kiểm chứng một fact là đúng hay thay sự chấp thuận của người dùng.

Mặc định lớp cấu hình cho phép xét tối đa 1.000 embedding và trả tối đa năm fact, với ngưỡng cosine tối thiểu 0,1; caller có thể thay đổi. Recall lấy rộng hơn để xếp lại rồi cắt limit và lọc similarity. Ngưỡng 0,1 của bộ nhớ khác ngưỡng relevance 0,30 của nguồn Chat. Một fact được xếp hạng cao không trở thành citation tài liệu nếu không có quan hệ nguồn canonical tương ứng.

### 4.9.4. Quan hệ đồ thị, notebook và thay đổi bộ nhớ

Memori tổ chức quan hệ dưới dạng bộ ba chủ thể–quan hệ–đối tượng và liên kết fact làm bằng chứng. Các bảng memori_knowledge_graph và memori_fact_graph_links giữ cấu trúc và truy nguyên của đồ thị bộ nhớ; các dịch vụ đồ thị hoặc tùy chọn Neo4j liên quan tuân theo cấu hình triển khai. Đây là đồ thị cá nhân, khác đồ thị học liệu LightRAG của workspace tại Mục 4.2.6. Hai lớp cùng có khái niệm thực thể/quan hệ nhưng không được trộn scope hoặc giả định tất cả đều nằm trong một kho duy nhất.

Graph search bộ nhớ có các đường vector, tìm triplet, duyệt quan hệ và kết hợp. Trong Chat, entity/workspace được truyền tường minh để giới hạn chủ thể. Việc duyệt graph bổ sung mối liên hệ từ dữ kiện đã được quản lý, không tạo quyền đọc fact của thành viên khác. Khi sửa hoặc xóa fact, liên kết bằng chứng graph cần được cập nhật hoặc gỡ; cache không được tiếp tục phản hồi nội dung cũ như thể fact còn hiệu lực.

Notebook là ghi chú được người dùng giữ lại từ thao tác trực tiếp hoặc sản phẩm học tập, được phân biệt bằng memory_type và source_type. Nội dung notebook không tự động chứng minh người học đã hiểu một khái niệm. Các quan sát chấm điểm và điều kiện confidence vẫn do learner service quản lý, dù một mục tiêu trong notebook có thể bổ sung ngữ cảnh cho đề xuất.

### 4.9.5. Bộ đệm và chính sách bộ nhớ trong Chat thống nhất

Cache ngữ cảnh dùng định danh người dùng, hội thoại và hash truy vấn phù hợp; bundle gồm memory, Memori và graph được lưu như một giá trị thống nhất, kể cả trường cố ý rỗng. TTL mặc định bundle là 600 giây; các khóa Memori riêng có thể là 900 giây. TTL giới hạn độ cũ nhưng không thay invalidation khi người dùng sửa hoặc xóa.

Đường invalidation tìm hội thoại trong workspace mà người dùng tạo hoặc đã gửi message, cộng cuộc hội thoại liên quan trực tiếp. Vì vậy, bộ nhớ cá nhân dùng trong conversation do người khác tạo cũng thuộc phạm vi làm mới. Recall cache miss có thể chạy các nhánh độc lập bằng session ngắn hạn; quá hạn hoặc hủy phải thu hồi tác vụ và kết nối. Nếu cache lỗi, đường đọc giảm cấp theo chính sách thay vì coi nội dung cache là nguồn dữ liệu gốc.

Bảng 4.11. Vai trò bộ nhớ trong Chat thống nhất

| Thành phần | Ngữ cảnh được sử dụng | Ranh giới bằng chứng |
|---|---|---|
| Lịch sử và summary | Giữ mạch trao đổi, giải tham chiếu trong câu hỏi | Không xem câu trả lời cũ là bằng chứng mới |
| Approved Memori và graph cá nhân | Mục tiêu, tùy chọn và dữ kiện đã được người dùng xác nhận | Đúng user/workspace; không suy đoán mastery từ lời tự kể |
| Học liệu và learner state | Bổ sung bằng chứng cho câu hỏi và quyết định có liên quan | Giữ xuất xứ, locator, observation và độ tin cậy tương ứng |
| Edit/reprocess | Lịch sử trước USER đang sửa; bỏ ngữ cảnh từ nhánh tương lai cũ | Không đưa summary hoặc memory suy ra từ nhánh bị thay vào kết quả mới |

Ví dụ, người dùng cho biết muốn học mỗi tối 30 phút và ưu tiên ví dụ Python. Hệ thống có thể đề xuất hai ứng viên cần duyệt; sau khi duyệt, các fact hỗ trợ cách trình bày và ràng buộc thời gian cho câu hỏi sau. Chúng không đủ để kết luận người dùng yếu hồi quy tuyến tính. Kết luận về điểm yếu cần các quan sát học tập có nguồn và điều kiện confidence của LearningDecisionAgent.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/85e3cc88ccfa0ed2.png)

Hình 4.15. Recall bộ nhớ cá nhân, xếp hạng và quản lý cache trong Chat thống nhất

## 4.10. Tính nguyên tử, outbox và recovery

Finalizer lưu thông điệp trả lời, trích dẫn, quyết định, phê duyệt, liên kết thông điệp kết quả và trạng thái kết thúc trong cùng giao dịch áp dụng. Sự kiện kết thúc phản ánh kết quả đã commit. Outbox quản lý thứ tự sự kiện theo lượt chạy, kết hợp thử lại và trạng thái dead-letter khi không thể phát thành công.

Send streaming, buffered Send và Edit dùng chung advisory lock theo conversation. Trong Edit, lịch sử được cắt trước USER đích; mọi nhánh cache/guardrail/sanitizer phải giữ semantics staging. Chỉ khi đủ điều kiện thành công mới cập nhật USER, xóa nhánh snapshot và công bố assistant mới. Study side effect cũng stage cùng transaction rồi dispatch sau commit.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/99386c01c8a05949.png)

Hình 4.16. Trình tự Chat P3 và ranh giới commit kết quả

Lượt P3 không phải Edit bị gián đoạn được đưa về resume_queued. Worker giành quyền xử lý bằng phép cập nhật có điều kiện và token sở hữu. Điểm khôi phục result_ready cho phép hoàn tất kết quả đã chuẩn bị; các giai đoạn sớm hơn được chạy lại với định danh chống lặp. Lượt Edit bị gián đoạn giữ nhánh hội thoại cũ. Lần thực thi ban đầu nằm trong vòng đời yêu cầu; worker phục hồi tiếp tục theo bước thay vì giữa dòng token.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/40d24c7803d60f67.png)

Hình 4.17. Thay thế nhánh hội thoại khi chỉnh sửa câu hỏi

![Sơ đồ hoặc giao diện minh họa](assets/report_media/a74680fd749ae12f.png)

Hình 4.18. Phục hồi lượt chạy P3 bằng quyền giữ xử lý và điểm khôi phục

![Sơ đồ hoặc giao diện minh họa](assets/report_media/1576ef90e1f6cb53.png)

Hình 4.19. Vòng đời workflow P0–P3 và HumanApproval

## 4.11. Phân tuyến thực thi và lựa chọn mô hình tự động

Hệ thống có hai tầng lựa chọn tự động. Tầng phân tuyến thực thi chọn Fast, RAG hoặc Multi-Agent theo yêu cầu xử lý. Tầng lựa chọn mô hình xác định nguồn cung cấp và mô hình sinh nội dung. Bộ quản lý thử các nhà cung cấp theo thứ tự khả dụng; riêng CloudCode xếp hạng ứng viên theo loại tác vụ, nhóm năng lực, độ trễ và độ tin cậy.

Trước khi gọi, bộ chọn lọc ứng viên theo quyền, hạn mức, cửa sổ ngữ cảnh và tính năng. Quyền sử dụng mô hình được theo dõi riêng với tính hợp lệ của khóa. Khi chọn thủ công, Chat giữ đúng ánh xạ mô hình; việc chuyển tài khoản chỉ áp dụng cho cùng mô hình theo chính sách. Chuyển mô hình dự phòng chỉ diễn ra trước token nội dung đầu tiên.

Đối với sinh nội dung văn bản trong Study, mô hình được chọn thủ công được thử trước. Khi lỗi được nhận diện là hết hạn mức, giới hạn tốc độ hoặc mô hình không còn được hỗ trợ, dịch vụ cho phép một lần gọi lại qua Auto và ghi nhận mô hình thực tế đã sử dụng. Những lỗi khác được chuyển về trạng thái thất bại, không tự động đổi mô hình theo ngoại lệ này. Chính sách Study văn bản không thay đổi quy tắc giữ nguyên mô hình của Chat thủ công hoặc của tác vụ tạo ảnh chọn thủ công.

Độ phù hợp của ứng viên CloudCode được khởi tạo theo nhóm năng lực và tác vụ. Thành phần tốc độ sử dụng độ trễ trung bình của các lượt gọi thành công; thành phần chi phí hiện có giá trị chung cho các ứng viên CloudCode. Vì vậy, bộ chọn hiện tối ưu theo thông tin vận hành và cấu hình năng lực, chưa phải mô hình dự đoán chất lượng đã được huấn luyện. Các thí nghiệm so sánh sử dụng mô hình cố định.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/a72655466d40d331.png)

Hình 4.20. Lựa chọn mô hình thủ công, tự động và dự phòng

## 4.12. Đặc điểm phương pháp và giới hạn nội tại

Phương pháp đề xuất kết hợp evidence contract, selective orchestration, kiểm chứng và decision policy trong cùng một đường kiểm soát. Điểm mạnh kỹ thuật là truy vết và giới hạn hành động. Giới hạn nội tại là dependency vào chất lượng retrieval, verdict của model kiểm chứng và chất lượng quan sát learner. Một vòng kiểm tra thứ hai không thể tự tạo bằng chứng mà corpus không có.

Kiến trúc cung cấp cơ sở tích hợp và quan sát các thành phần. Chương 6 đánh giá những nhiệm vụ đã có dữ liệu, đồng thời phân biệt kết quả thực nghiệm với chức năng mới chỉ được kiểm ở mức hợp đồng phần mềm.

## 4.13. Thiết kế cơ sở dữ liệu

### 4.13.1. Tổ chức lược đồ và quy ước quan hệ

Lược đồ quan hệ của hệ thống gồm 78 bảng, 871 thuộc tính và 139 ràng buộc khóa ngoại trong 14 miền. Khóa ngoại SQL được phân biệt với tham chiếu trong JSON; không suy ra ràng buộc cơ sở dữ liệu chỉ từ tên thuộc tính. Các bảng phục vụ tương thích dữ liệu được giữ trong lược đồ nhưng không đồng nghĩa mọi thao tác cũ còn xuất hiện trên giao diện.

### 4.13.2. Các chuỗi quan hệ nghiệp vụ chủ đạo

Workspace liên kết người dùng và nguồn học liệu. Tài liệu có phiên bản, đoạn trích và tài sản ảnh/bảng; trích dẫn liên kết đáp án với nguồn. Lượt thực thi liên kết thông điệp yêu cầu, tác tử, bước, công việc và kết quả. Nhiệm vụ nhóm có nhiều lần thực hiện theo thời gian nhưng chỉ một lần đang giữ quyền xử lý. Hồ sơ học tập liên kết quan sát với đúng người học, khái niệm và nguồn kết quả. Lịch sử Sổ tay được tách theo trang và luồng trao đổi.

### 4.13.3. Danh tính và quyền workspace

Bảng 4.12. Các bảng thuộc miền danh tính và quyền workspace

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| users | id | created_by → users.id |
| refresh_tokens | id | user_id → users.id |
| notifications | id | recipient_user_id → users.id; sender_user_id → users.id |
| workspaces | id | owner_id → users.id |
| workspace_users | workspace_id, user_id | user_id → users.id; workspace_id → workspaces.id |
| user_preferences | user_id | user_id → users.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8758e7cb1758f4d8.png)

Hình 4.21. Mô hình dữ liệu miền danh tính và quyền workspace: users, refresh_tokens, notifications

![Sơ đồ hoặc giao diện minh họa](assets/report_media/9d9b97350e86dba5.png)

Hình 4.22. Mô hình dữ liệu miền danh tính và quyền workspace: workspaces, workspace_users, user_preferences

users

Bảng 4.13. Thuộc tính bảng users

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| email | VARCHAR(255) | Không | UNIQUE |
| password_hash | VARCHAR(255) | Không | Không khai báo khóa riêng |
| full_name | VARCHAR(255) | Có | Không khai báo khóa riêng |
| google_id | VARCHAR(255) | Có | UNIQUE |
| avatar_url | VARCHAR(500) | Có | Không khai báo khóa riêng |
| role_global | VARCHAR(50) | Không | Không khai báo khóa riêng |
| is_active | BOOLEAN | Không | Không khai báo khóa riêng |
| email_verified_at | DATETIME | Có | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |
| last_login_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (email); (google_id).

refresh_tokens

Bảng 4.14. Thuộc tính bảng refresh_tokens

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK → users.id |
| token_hash | VARCHAR(255) | Không | Không khai báo khóa riêng |
| expires_at | DATETIME | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| revoked_at | DATETIME | Có | Không khai báo khóa riêng |
| ip_address | VARCHAR(45) | Có | Không khai báo khóa riêng |

notifications

Bảng 4.15. Thuộc tính bảng notifications

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| recipient_user_id | UUID | Không | FK → users.id |
| sender_user_id | UUID | Có | FK → users.id |
| title | VARCHAR(255) | Không | Không khai báo khóa riêng |
| message | TEXT | Không | Không khai báo khóa riêng |
| type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| severity | VARCHAR(20) | Không | Không khai báo khóa riêng |
| action_url | VARCHAR(500) | Có | Không khai báo khóa riêng |
| is_read | BOOLEAN | Không | Không khai báo khóa riêng |
| read_at | DATETIME | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

workspaces

Bảng 4.16. Thuộc tính bảng workspaces

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| name | VARCHAR(255) | Không | Không khai báo khóa riêng |
| owner_id | UUID | Không | FK → users.id |
| plan | VARCHAR(50) | Không | Không khai báo khóa riêng |
| answer_policy | VARCHAR(20) | Không | Không khai báo khóa riêng |
| evidence_threshold | FLOAT | Không | Không khai báo khóa riêng |
| allow_function_calling | BOOLEAN | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

workspace_users

Bảng 4.17. Thuộc tính bảng workspace_users

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| workspace_id | UUID | Không | PK; FK → workspaces.id |
| user_id | UUID | Không | PK; FK → users.id |
| role | VARCHAR(20) | Không | Không khai báo khóa riêng |
| joined_at | DATETIME | Không | Không khai báo khóa riêng |

user_preferences

Bảng 4.18. Thuộc tính bảng user_preferences

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| user_id | UUID | Không | PK; FK → users.id |
| settings_json | JSONB | Không | Không khai báo khóa riêng |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.19. Quan hệ tham chiếu miền danh tính và quyền workspace

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| notifications.recipient_user_id → users.id | 1 cha / 0..N con | CASCADE |
| notifications.sender_user_id → users.id | 0..1 cha / 0..N con | SET NULL |
| refresh_tokens.user_id → users.id | 1 cha / 0..N con | CASCADE |
| user_preferences.user_id → users.id | 1 cha / 0..1 con | CASCADE |
| users.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| workspace_users.user_id → users.id | 1 cha / 0..N con | CASCADE |
| workspace_users.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| workspaces.owner_id → users.id | 1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |

### 4.13.4. Học liệu, phiên bản và neo trích dẫn

Bảng 4.20. Các bảng thuộc miền học liệu, phiên bản và neo trích dẫn

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| document_categories | id | workspace_id → workspaces.id |
| documents | id | category_id → document_categories.id; created_by → users.id; workspace_id → workspaces.id |
| document_versions | id | document_id → documents.id |
| chunks | id | document_version_id → document_versions.id |
| graph_chunk_mappings | id | chunk_id → chunks.id; document_id → documents.id; document_version_id → document_versions.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/db6eae61ef66c2b1.png)

Hình 4.23. Mô hình dữ liệu miền học liệu, phiên bản và neo trích dẫn: document_categories, documents

![Sơ đồ hoặc giao diện minh họa](assets/report_media/622e264930ba9b7e.png)

Hình 4.24. Mô hình dữ liệu miền học liệu, phiên bản và neo trích dẫn: document_versions, chunks

![Sơ đồ hoặc giao diện minh họa](assets/report_media/c77e03a15d87b9f4.png)

Hình 4.25. Mô hình dữ liệu miền học liệu, phiên bản và neo trích dẫn: graph_chunk_mappings

document_categories

Bảng 4.21. Thuộc tính bảng document_categories

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| name | VARCHAR(255) | Không | Không khai báo khóa riêng |
| slug | VARCHAR(255) | Không | Không khai báo khóa riêng |
| description | TEXT | Có | Không khai báo khóa riêng |
| content_summary | TEXT | Có | Không khai báo khóa riêng |
| keywords | ARRAY | Có | Không khai báo khóa riêng |
| icon | VARCHAR(50) | Có | Không khai báo khóa riêng |
| color | VARCHAR(20) | Có | Không khai báo khóa riêng |
| display_order | INTEGER | Không | Không khai báo khóa riêng |
| is_auto_generated | BOOLEAN | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (slug, workspace_id).

documents

Bảng 4.22. Thuộc tính bảng documents

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| category_id | UUID | Có | FK → document_categories.id |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| doc_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| source | VARCHAR(50) | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| content_checksum_sha256 | VARCHAR(64) | Có | Không khai báo khóa riêng |
| processing_progress | INTEGER | Không | Không khai báo khóa riêng |
| processing_step | VARCHAR(500) | Có | Không khai báo khóa riêng |
| content_summary | TEXT | Có | Không khai báo khóa riêng |
| main_headings | ARRAY | Có | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

document_versions

Bảng 4.23. Thuộc tính bảng document_versions

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_id | UUID | Không | FK → documents.id |
| version | INTEGER | Không | Không khai báo khóa riêng |
| original_file_key | VARCHAR(500) | Không | Không khai báo khóa riêng |
| mime_type | VARCHAR(100) | Có | Không khai báo khóa riêng |
| size_bytes | BIGINT | Có | Không khai báo khóa riêng |
| checksum_sha256 | VARCHAR(64) | Có | Không khai báo khóa riêng |
| parser | VARCHAR(50) | Không | Không khai báo khóa riêng |
| parse_method | VARCHAR(20) | Không | Không khai báo khóa riêng |
| language_detected | VARCHAR(10) | Có | Không khai báo khóa riêng |
| page_count | INTEGER | Có | Không khai báo khóa riêng |
| extracted_text_key | VARCHAR(500) | Có | Không khai báo khóa riêng |
| extracted_md_key | VARCHAR(500) | Có | Không khai báo khóa riêng |
| structured_json_key | VARCHAR(500) | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (document_id, version).

chunks

Bảng 4.24. Thuộc tính bảng chunks

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_version_id | UUID | Không | FK → document_versions.id |
| chunk_index | INTEGER | Không | Không khai báo khóa riêng |
| content | TEXT | Có | Không khai báo khóa riêng |
| token_count | INTEGER | Có | Không khai báo khóa riêng |
| page_start | INTEGER | Có | Không khai báo khóa riêng |
| page_end | INTEGER | Có | Không khai báo khóa riêng |
| bbox_json | JSONB | Có | Không khai báo khóa riêng |
| section_title | VARCHAR(500) | Có | Không khai báo khóa riêng |
| section_path | JSONB | Có | Không khai báo khóa riêng |
| timestamp_start | FLOAT | Có | Không khai báo khóa riêng |
| timestamp_end | FLOAT | Có | Không khai báo khóa riêng |
| parser | VARCHAR(100) | Có | Không khai báo khóa riêng |
| source_metadata | JSONB | Có | Không khai báo khóa riêng |
| hash | VARCHAR(64) | Có | Không khai báo khóa riêng |
| chunk_type | VARCHAR(50) | Có | Không khai báo khóa riêng |
| entities | ARRAY | Có | Không khai báo khóa riêng |
| topics | ARRAY | Có | Không khai báo khóa riêng |
| summary | VARCHAR(500) | Có | Không khai báo khóa riêng |
| importance_score | FLOAT | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| embedding | VECTOR(768) | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (chunk_index, document_version_id).

graph_chunk_mappings

Bảng 4.25. Thuộc tính bảng graph_chunk_mappings

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| document_id | UUID | Không | FK → documents.id |
| document_version_id | UUID | Không | FK → document_versions.id |
| chunk_id | UUID | Không | FK → chunks.id |
| lightrag_chunk_id | VARCHAR(255) | Không | Không khai báo khóa riêng |
| source_path | VARCHAR(500) | Có | Không khai báo khóa riêng |
| match_score | FLOAT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (lightrag_chunk_id, workspace_id).

Bảng 4.26. Quan hệ tham chiếu miền học liệu, phiên bản và neo trích dẫn

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| chunks.document_version_id → document_versions.id | 1 cha / 0..N con | CASCADE |
| document_categories.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| document_versions.document_id → documents.id | 1 cha / 0..N con | CASCADE |
| documents.category_id → document_categories.id | 0..1 cha / 0..N con | SET NULL |
| documents.created_by → users.id | 0..1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |
| documents.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| graph_chunk_mappings.chunk_id → chunks.id | 1 cha / 0..N con | CASCADE |
| graph_chunk_mappings.document_id → documents.id | 1 cha / 0..N con | CASCADE |
| graph_chunk_mappings.document_version_id → document_versions.id | 1 cha / 0..N con | CASCADE |
| graph_chunk_mappings.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.5. Chỉ mục đa phương thức và xuất bản Graph

Bảng 4.27. Các bảng thuộc miền chỉ mục đa phương thức và xuất bản graph

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| multimodal_assets | id | document_version_id → document_versions.id; parent_chunk_id → chunks.id |
| multimodal_asset_embeddings | id | asset_id → multimodal_assets.id |
| document_index_capabilities | id | document_version_id → document_versions.id |
| embedding_models | id | Không khai báo |
| chunk_embeddings | id | chunk_id → chunks.id; embedding_model_id → embedding_models.id |
| workspace_graph_publications | workspace_id | publishing_job_id → jobs.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/77b1297803ad56a4.png)

Hình 4.26. Mô hình dữ liệu miền chỉ mục đa phương thức và xuất bản graph: multimodal_assets, multimodal_asset_embeddings, document_index_capabilities

![Sơ đồ hoặc giao diện minh họa](assets/report_media/df03ff0fbf8c0157.png)

Hình 4.27. Mô hình dữ liệu miền chỉ mục đa phương thức và xuất bản graph: embedding_models, chunk_embeddings, workspace_graph_publications

multimodal_assets

Bảng 4.28. Thuộc tính bảng multimodal_assets

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_version_id | UUID | Không | FK → document_versions.id |
| parent_chunk_id | UUID | Không | FK → chunks.id |
| asset_key | VARCHAR(160) | Không | Không khai báo khóa riêng |
| modality | VARCHAR(20) | Không | Không khai báo khóa riêng |
| object_key | VARCHAR(500) | Có | Không khai báo khóa riêng |
| mime_type | VARCHAR(100) | Có | Không khai báo khóa riêng |
| search_text | TEXT | Không | Không khai báo khóa riêng |
| locator_json | JSONB | Không | Không khai báo khóa riêng |
| source_metadata | JSONB | Không | Không khai báo khóa riêng |
| content_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (asset_key, document_version_id).

multimodal_asset_embeddings

Bảng 4.29. Thuộc tính bảng multimodal_asset_embeddings

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| asset_id | UUID | Không | FK → multimodal_assets.id |
| model_name | VARCHAR(255) | Không | Không khai báo khóa riêng |
| native_dimension | INTEGER | Không | Không khai báo khóa riêng |
| storage_dimension | INTEGER | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| embedding | VECTOR(768) | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (asset_id, model_name).

document_index_capabilities

Bảng 4.30. Thuộc tính bảng document_index_capabilities

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_version_id | UUID | Không | FK → document_versions.id |
| capability | VARCHAR(30) | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| model_name | VARCHAR(255) | Có | Không khai báo khóa riêng |
| item_count | INTEGER | Không | Không khai báo khóa riêng |
| error_code | VARCHAR(100) | Có | Không khai báo khóa riêng |
| details_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (capability, document_version_id).

embedding_models

Bảng 4.31. Thuộc tính bảng embedding_models

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| name | VARCHAR(255) | Không | UNIQUE |
| provider | VARCHAR(50) | Không | Không khai báo khóa riêng |
| dimension | INTEGER | Không | Không khai báo khóa riêng |
| is_active | BOOLEAN | Không | Không khai báo khóa riêng |
| is_default | BOOLEAN | Không | Không khai báo khóa riêng |
| config_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (name).

chunk_embeddings

Bảng 4.32. Thuộc tính bảng chunk_embeddings

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| chunk_id | UUID | Không | FK → chunks.id |
| embedding_model_id | UUID | Không | FK → embedding_models.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| embedding | VECTOR(768) | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (chunk_id, embedding_model_id).

workspace_graph_publications

Bảng 4.33. Thuộc tính bảng workspace_graph_publications

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| workspace_id | UUID | Không | PK; FK → workspaces.id |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| publishing_job_id | UUID | Có | FK → jobs.id |
| last_error | TEXT | Có | Không khai báo khóa riêng |
| started_at | DATETIME | Có | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.34. Quan hệ tham chiếu miền chỉ mục đa phương thức và xuất bản graph

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| chunk_embeddings.chunk_id → chunks.id | 1 cha / 0..N con | CASCADE |
| chunk_embeddings.embedding_model_id → embedding_models.id | 1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |
| document_index_capabilities.document_version_id → document_versions.id | 1 cha / 0..N con | CASCADE |
| multimodal_asset_embeddings.asset_id → multimodal_assets.id | 1 cha / 0..N con | CASCADE |
| multimodal_assets.document_version_id → document_versions.id | 1 cha / 0..N con | CASCADE |
| multimodal_assets.parent_chunk_id → chunks.id | 1 cha / 0..N con | CASCADE |
| workspace_graph_publications.publishing_job_id → jobs.id | 0..1 cha / 0..N con | SET NULL |
| workspace_graph_publications.workspace_id → workspaces.id | 1 cha / 0..1 con | CASCADE |

### 4.13.6. Hội thoại, thông điệp và trích dẫn

Bảng 4.35. Các bảng thuộc miền hội thoại, thông điệp và trích dẫn

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| conversations | id | created_by → users.id; workspace_id → workspaces.id |
| messages | id | conversation_id → conversations.id; created_by → users.id |
| citations | id | chunk_id → chunks.id; message_id → messages.id |
| conversation_summaries | id | conversation_id → conversations.id |
| summaries | id | created_by → users.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/5f566b2cb3b941a2.png)

Hình 4.28. Mô hình dữ liệu miền hội thoại, thông điệp và trích dẫn: conversations, messages

![Sơ đồ hoặc giao diện minh họa](assets/report_media/c087e40b5a7aa698.png)

Hình 4.29. Mô hình dữ liệu miền hội thoại, thông điệp và trích dẫn: citations, conversation_summaries, summaries

conversations

Bảng 4.36. Thuộc tính bảng conversations

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| title | VARCHAR(500) | Có | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |
| deleted_at | DATETIME | Có | Không khai báo khóa riêng |
| is_pinned | BOOLEAN | Không | Không khai báo khóa riêng |
| is_archived | BOOLEAN | Không | Không khai báo khóa riêng |
| note | TEXT | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (id, workspace_id).

messages

Bảng 4.37. Thuộc tính bảng messages

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| conversation_id | UUID | Không | FK → conversations.id |
| role | VARCHAR(20) | Không | Không khai báo khóa riêng |
| content | TEXT | Không | Không khai báo khóa riêng |
| provider | VARCHAR(50) | Có | Không khai báo khóa riêng |
| model | VARCHAR(100) | Có | Không khai báo khóa riêng |
| prompt_tokens | INTEGER | Có | Không khai báo khóa riêng |
| completion_tokens | INTEGER | Có | Không khai báo khóa riêng |
| latency_ms | INTEGER | Có | Không khai báo khóa riêng |
| policy_mode | VARCHAR(20) | Có | Không khai báo khóa riêng |
| best_retrieval_score | FLOAT | Có | Không khai báo khóa riêng |
| fallback_used | BOOLEAN | Không | Không khai báo khóa riêng |
| attached_image | TEXT | Có | Không khai báo khóa riêng |
| metadata | JSONB | Có | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

citations

Bảng 4.38. Thuộc tính bảng citations

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| message_id | UUID | Không | FK → messages.id |
| chunk_id | UUID | Không | FK → chunks.id |
| score | FLOAT | Không | Không khai báo khóa riêng |
| position | INTEGER | Không | Không khai báo khóa riêng |
| quote | TEXT | Có | Không khai báo khóa riêng |
| page | INTEGER | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

conversation_summaries

Bảng 4.39. Thuộc tính bảng conversation_summaries

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| conversation_id | UUID | Không | FK → conversations.id |
| summary_text | TEXT | Không | Không khai báo khóa riêng |
| messages_summarized | INTEGER | Không | Không khai báo khóa riêng |
| version | INTEGER | Không | Không khai báo khóa riêng |
| parent_version | INTEGER | Có | Không khai báo khóa riêng |
| is_latest | BOOLEAN | Không | Không khai báo khóa riêng |
| summary_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| token_count | INTEGER | Có | Không khai báo khóa riêng |
| meta_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (conversation_id, version).

summaries

Bảng 4.40. Thuộc tính bảng summaries

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| document_ids | ARRAY | Không | Không khai báo khóa riêng |
| audience | VARCHAR(20) | Không | Không khai báo khóa riêng |
| format | VARCHAR(20) | Không | Không khai báo khóa riêng |
| language | VARCHAR(10) | Không | Không khai báo khóa riêng |
| content | TEXT | Không | Không khai báo khóa riêng |
| citations_json | JSONB | Có | Không khai báo khóa riêng |
| word_count | INTEGER | Không | Không khai báo khóa riêng |
| focus_topics | ARRAY | Có | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.41. Quan hệ tham chiếu miền hội thoại, thông điệp và trích dẫn

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| citations.chunk_id → chunks.id | 1 cha / 0..N con | CASCADE |
| citations.message_id → messages.id | 1 cha / 0..N con | CASCADE |
| conversation_summaries.conversation_id → conversations.id | 1 cha / 0..N con | CASCADE |
| conversations.created_by → users.id | 0..1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |
| conversations.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| messages.conversation_id → conversations.id | 1 cha / 0..N con | CASCADE |
| messages.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| summaries.created_by → users.id | 0..1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |
| summaries.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.7. Agent, trạng thái và dấu vết bền vững

Bảng 4.42. Các bảng thuộc miền agent, trạng thái và dấu vết bền vững

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| agent_runs | id | conversation_id → conversations.id; request_message_id → messages.id; response_message_id → messages.id; user_id → users.id; workspace_id → workspaces.id |
| agent_steps | id | run_id → agent_runs.id |
| agent_tool_calls | id | run_id → agent_runs.id; step_id → agent_steps.id |
| agent_evidence | id | chunk_id → chunks.id; document_id → documents.id; run_id → agent_runs.id |
| agent_decisions | id | run_id → agent_runs.id; step_id → agent_steps.id |
| human_approvals | id | decision_id → agent_decisions.id; execution_job_id → jobs.id; resolved_by → users.id; run_id → agent_runs.id |
| workflow_outbox | event_id | run_id → agent_runs.id; step_id → agent_steps.id |
| agent_team_tasks | id | root_run_id → agent_runs.id |
| agent_team_task_attempts | id | actor_run_id → agent_runs.id; task_id → agent_team_tasks.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/5e58b207ad35270c.png)

Hình 4.30. Mô hình dữ liệu miền agent, trạng thái và dấu vết bền vững: agent_runs, agent_steps

![Sơ đồ hoặc giao diện minh họa](assets/report_media/d3064cf74f1fbb4a.png)

Hình 4.31. Mô hình dữ liệu miền agent, trạng thái và dấu vết bền vững: agent_tool_calls, agent_evidence, agent_decisions

![Sơ đồ hoặc giao diện minh họa](assets/report_media/29f68b6024c63ff4.png)

Hình 4.32. Mô hình dữ liệu miền agent, trạng thái và dấu vết bền vững: human_approvals, workflow_outbox, agent_team_tasks

![Sơ đồ hoặc giao diện minh họa](assets/report_media/920298f34b43bb24.png)

Hình 4.33. Mô hình dữ liệu miền agent, trạng thái và dấu vết bền vững: agent_team_task_attempts

agent_runs

Bảng 4.43. Thuộc tính bảng agent_runs

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| user_id | UUID | Không | FK → users.id |
| conversation_id | UUID | Có | FK → conversations.id |
| request_message_id | UUID | Có | FK → messages.id |
| response_message_id | UUID | Có | FK → messages.id |
| goal | TEXT | Không | Không khai báo khóa riêng |
| route | VARCHAR(30) | Không | Không khai báo khóa riêng |
| variant | VARCHAR(20) | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| workflow_version | VARCHAR(100) | Không | Không khai báo khóa riêng |
| state_version | INTEGER | Không | Không khai báo khóa riêng |
| event_sequence | INTEGER | Không | Không khai báo khóa riêng |
| state_json | JSONB | Không | Không khai báo khóa riêng |
| plan_json | JSONB | Không | Không khai báo khóa riêng |
| budget_json | JSONB | Không | Không khai báo khóa riêng |
| provenance_json | JSONB | Không | Không khai báo khóa riêng |
| trace_id | VARCHAR(100) | Có | Không khai báo khóa riêng |
| error_code | VARCHAR(100) | Có | Không khai báo khóa riêng |
| recovery_lease_owner | VARCHAR(160) | Có | Không khai báo khóa riêng |
| recovery_lease_token | UUID | Có | Không khai báo khóa riêng |
| recovery_lease_expires_at | DATETIME | Có | Không khai báo khóa riêng |
| recovery_heartbeat_at | DATETIME | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |
| completed_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (response_message_id).

agent_steps

Bảng 4.44. Thuộc tính bảng agent_steps

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK → agent_runs.id |
| step_key | VARCHAR(160) | Không | Không khai báo khóa riêng |
| sequence | INTEGER | Không | Không khai báo khóa riêng |
| agent | VARCHAR(100) | Không | Không khai báo khóa riêng |
| objective | TEXT | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| attempt | INTEGER | Không | Không khai báo khóa riêng |
| input_summary | TEXT | Có | Không khai báo khóa riêng |
| output_summary | TEXT | Có | Không khai báo khóa riêng |
| confidence | FLOAT | Có | Không khai báo khóa riêng |
| provider_used | VARCHAR(50) | Có | Không khai báo khóa riêng |
| model_used | VARCHAR(160) | Có | Không khai báo khóa riêng |
| input_tokens | INTEGER | Không | Không khai báo khóa riêng |
| output_tokens | INTEGER | Không | Không khai báo khóa riêng |
| cost_usd | NUMERIC(12, 6) | Không | Không khai báo khóa riêng |
| retry_count | INTEGER | Không | Không khai báo khóa riêng |
| lease_owner | VARCHAR(160) | Có | Không khai báo khóa riêng |
| lease_token | UUID | Có | Không khai báo khóa riêng |
| lease_expires_at | DATETIME | Có | Không khai báo khóa riêng |
| heartbeat_at | DATETIME | Có | Không khai báo khóa riêng |
| error_code | VARCHAR(100) | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| started_at | DATETIME | Có | Không khai báo khóa riêng |
| completed_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (attempt, run_id, step_key).

agent_tool_calls

Bảng 4.45. Thuộc tính bảng agent_tool_calls

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK → agent_runs.id |
| step_id | UUID | Không | FK → agent_steps.id |
| tool_name | VARCHAR(120) | Không | Không khai báo khóa riêng |
| tool_version | VARCHAR(50) | Không | Không khai báo khóa riêng |
| risk | VARCHAR(30) | Không | Không khai báo khóa riêng |
| normalized_input_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| input_json | JSONB | Không | Không khai báo khóa riêng |
| output_summary | TEXT | Có | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| latency_ms | INTEGER | Không | Không khai báo khóa riêng |
| input_tokens | INTEGER | Không | Không khai báo khóa riêng |
| output_tokens | INTEGER | Không | Không khai báo khóa riêng |
| cost_usd | NUMERIC(12, 6) | Không | Không khai báo khóa riêng |
| idempotency_key | VARCHAR(64) | Không | UNIQUE |
| error_code | VARCHAR(100) | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| completed_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (idempotency_key).

agent_evidence

Bảng 4.46. Thuộc tính bảng agent_evidence

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK → agent_runs.id |
| source_type | VARCHAR(30) | Không | Không khai báo khóa riêng |
| modality | VARCHAR(20) | Không | Không khai báo khóa riêng |
| document_id | UUID | Có | FK → documents.id |
| chunk_id | UUID | Có | FK → chunks.id |
| artifact_id | UUID | Có | Không khai báo khóa riêng |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| excerpt | TEXT | Không | Không khai báo khóa riêng |
| locator_json | JSONB | Không | Không khai báo khóa riêng |
| retrieval_score | FLOAT | Không | Không khai báo khóa riêng |
| rerank_score | FLOAT | Có | Không khai báo khóa riêng |
| provenance_json | JSONB | Không | Không khai báo khóa riêng |
| content_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| access_scope | VARCHAR(160) | Không | Không khai báo khóa riêng |
| tool_name | VARCHAR(120) | Không | Không khai báo khóa riêng |
| tool_version | VARCHAR(50) | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

agent_decisions

Bảng 4.47. Thuộc tính bảng agent_decisions

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK → agent_runs.id |
| step_id | UUID | Có | FK → agent_steps.id |
| decision_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| options_json | JSONB | Không | Không khai báo khóa riêng |
| selected_option | VARCHAR(50) | Không | Không khai báo khóa riêng |
| rationale_summary | TEXT | Không | Không khai báo khóa riêng |
| confidence | FLOAT | Không | Không khai báo khóa riêng |
| evidence_ids | ARRAY | Không | Không khai báo khóa riêng |
| approval_required | BOOLEAN | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| idempotency_key | VARCHAR(64) | Có | UNIQUE |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (idempotency_key).

human_approvals

Bảng 4.48. Thuộc tính bảng human_approvals

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK → agent_runs.id |
| decision_id | UUID | Không | FK → agent_decisions.id |
| requested_action | TEXT | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| resolved_by | UUID | Có | FK → users.id |
| execution_job_id | UUID | Có | FK → jobs.id |
| comment | TEXT | Có | Không khai báo khóa riêng |
| requested_at | DATETIME | Không | Không khai báo khóa riêng |
| resolved_at | DATETIME | Có | Không khai báo khóa riêng |

workflow_outbox

Bảng 4.49. Thuộc tính bảng workflow_outbox

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| event_id | UUID | Không | PK |
| aggregate_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| aggregate_id | UUID | Không | Không khai báo khóa riêng |
| run_id | UUID | Không | FK → agent_runs.id |
| step_id | UUID | Có | FK → agent_steps.id |
| event_type | VARCHAR(60) | Không | Không khai báo khóa riêng |
| schema_version | VARCHAR(50) | Không | Không khai báo khóa riêng |
| sequence | INTEGER | Không | Không khai báo khóa riêng |
| payload_json | JSONB | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| attempts | INTEGER | Không | Không khai báo khóa riêng |
| available_at | DATETIME | Không | Không khai báo khóa riêng |
| published_at | DATETIME | Có | Không khai báo khóa riêng |
| last_error | TEXT | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (run_id, sequence).

agent_team_tasks

Bảng 4.50. Thuộc tính bảng agent_team_tasks

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| root_run_id | UUID | Không | FK → agent_runs.id |
| task_key | VARCHAR(40) | Có | Không khai báo khóa riêng |
| requester_id | UUID | Không | Không khai báo khóa riêng |
| requested_assignee_id | UUID | Có | Không khai báo khóa riêng |
| assignee_id | UUID | Có | Không khai báo khóa riêng |
| title | VARCHAR(160) | Không | Không khai báo khóa riêng |
| goal | TEXT | Không | Không khai báo khóa riêng |
| expected_output | VARCHAR(1000) | Không | Không khai báo khóa riêng |
| depends_on | ARRAY | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| phase | VARCHAR(24) | Không | Không khai báo khóa riêng |
| reason | VARCHAR(64) | Có | Không khai báo khóa riêng |
| result_exchange_id | UUID | Có | Không khai báo khóa riêng |
| result_event_id | UUID | Có | Không khai báo khóa riêng |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |
| completed_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (root_run_id, task_key).

agent_team_task_attempts

Bảng 4.51. Thuộc tính bảng agent_team_task_attempts

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| task_id | UUID | Không | FK → agent_team_tasks.id |
| actor_run_id | UUID | Không | FK → agent_runs.id |
| attempt | INTEGER | Không | Không khai báo khóa riêng |
| lease_token | UUID | Không | UNIQUE |
| lease_expires_at | DATETIME | Không | Không khai báo khóa riêng |
| heartbeat_at | DATETIME | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| started_at | DATETIME | Không | Không khai báo khóa riêng |
| completed_at | DATETIME | Có | Không khai báo khóa riêng |
| error_code | VARCHAR(64) | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (actor_run_id); (attempt, task_id); (lease_token).

Bảng 4.52. Quan hệ tham chiếu miền agent, trạng thái và dấu vết bền vững

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| agent_decisions.run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| agent_decisions.step_id → agent_steps.id | 0..1 cha / 0..N con | SET NULL |
| agent_evidence.chunk_id → chunks.id | 0..1 cha / 0..N con | SET NULL |
| agent_evidence.document_id → documents.id | 0..1 cha / 0..N con | SET NULL |
| agent_evidence.run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| agent_runs.conversation_id → conversations.id | 0..1 cha / 0..N con | SET NULL |
| agent_runs.request_message_id → messages.id | 0..1 cha / 0..N con | SET NULL |
| agent_runs.response_message_id → messages.id | 0..1 cha / 0..1 con | SET NULL |
| agent_runs.user_id → users.id | 1 cha / 0..N con | CASCADE |
| agent_runs.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| agent_steps.run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| agent_team_task_attempts.actor_run_id → agent_runs.id | 1 cha / 0..1 con | CASCADE |
| agent_team_task_attempts.task_id → agent_team_tasks.id | 1 cha / 0..N con | CASCADE |
| agent_team_tasks.root_run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| agent_tool_calls.run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| agent_tool_calls.step_id → agent_steps.id | 1 cha / 0..N con | CASCADE |
| human_approvals.decision_id → agent_decisions.id | 1 cha / 0..N con | CASCADE |
| human_approvals.execution_job_id → jobs.id | 0..1 cha / 0..N con | SET NULL |
| human_approvals.resolved_by → users.id | 0..1 cha / 0..N con | SET NULL |
| human_approvals.run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| workflow_outbox.run_id → agent_runs.id | 1 cha / 0..N con | CASCADE |
| workflow_outbox.step_id → agent_steps.id | 0..1 cha / 0..N con | SET NULL |

### 4.13.8. Hồ sơ người học và quyết định

Bảng 4.53. Các bảng thuộc miền hồ sơ người học và quyết định

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| learning_concepts | id | workspace_id → workspaces.id |
| learner_mastery | id | concept_id → learning_concepts.id; user_id → users.id; workspace_id → workspaces.id |
| learning_observations | id | concept_id → learning_concepts.id; user_id → users.id; workspace_id → workspaces.id |
| learning_goals | id | user_id → users.id; workspace_id → workspaces.id |
| study_recommendations | id | decision_id → agent_decisions.id; run_id → agent_runs.id; user_id → users.id; workspace_id → workspaces.id |
| learning_tasks | id | user_id → users.id; workspace_id → workspaces.id |
| learning_calendar_events | id | parent_id → learning_calendar_events.id; task_id → learning_tasks.id; user_id → users.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/51f74551cf031629.png)

Hình 4.34. Mô hình dữ liệu miền hồ sơ người học và quyết định: learning_concepts, learner_mastery, learning_observations

![Sơ đồ hoặc giao diện minh họa](assets/report_media/de4acc655a4f4574.png)

Hình 4.35. Mô hình dữ liệu miền hồ sơ người học và quyết định: learning_goals, study_recommendations, learning_tasks

![Sơ đồ hoặc giao diện minh họa](assets/report_media/d128bc0c10b70622.png)

Hình 4.36. Mô hình dữ liệu miền hồ sơ người học và quyết định: learning_calendar_events

learning_concepts

Bảng 4.54. Thuộc tính bảng learning_concepts

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| concept_key | VARCHAR(160) | Không | Không khai báo khóa riêng |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| description | TEXT | Có | Không khai báo khóa riêng |
| metadata_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (concept_key, workspace_id).

learner_mastery

Bảng 4.55. Thuộc tính bảng learner_mastery

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| concept_id | UUID | Không | FK → learning_concepts.id |
| mastery | FLOAT | Không | Không khai báo khóa riêng |
| confidence | FLOAT | Không | Không khai báo khóa riêng |
| attempts_count | INTEGER | Không | Không khai báo khóa riêng |
| correct_count | INTEGER | Không | Không khai báo khóa riêng |
| last_observed_at | DATETIME | Có | Không khai báo khóa riêng |
| next_review_at | DATETIME | Có | Không khai báo khóa riêng |
| algorithm_version | VARCHAR(100) | Không | Không khai báo khóa riêng |
| source_summary_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (concept_id, user_id, workspace_id).

learning_observations

Bảng 4.56. Thuộc tính bảng learning_observations

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| concept_id | UUID | Có | FK → learning_concepts.id |
| source_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| source_id | UUID | Có | Không khai báo khóa riêng |
| idempotency_key | VARCHAR(180) | Có | Không khai báo khóa riêng |
| score | FLOAT | Không | Không khai báo khóa riêng |
| weight | FLOAT | Không | Không khai báo khóa riêng |
| evidence_json | JSONB | Không | Không khai báo khóa riêng |
| metadata_json | JSONB | Không | Không khai báo khóa riêng |
| observed_at | DATETIME | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

learning_goals

Bảng 4.57. Thuộc tính bảng learning_goals

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| target_at | DATETIME | Có | Không khai báo khóa riêng |
| available_minutes_per_day | INTEGER | Có | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| constraints_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

study_recommendations

Bảng 4.58. Thuộc tính bảng study_recommendations

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Có | FK → agent_runs.id |
| decision_id | UUID | Có | FK → agent_decisions.id |
| user_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| action_type | VARCHAR(60) | Không | Không khai báo khóa riêng |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| rationale_summary | TEXT | Không | Không khai báo khóa riêng |
| confidence | FLOAT | Không | Không khai báo khóa riêng |
| priority_score | FLOAT | Không | Không khai báo khóa riêng |
| expected_benefit | FLOAT | Không | Không khai báo khóa riêng |
| estimated_minutes | INTEGER | Không | Không khai báo khóa riêng |
| difficulty | VARCHAR(30) | Không | Không khai báo khóa riêng |
| evidence_ids | ARRAY | Không | Không khai báo khóa riêng |
| alternatives_json | JSONB | Không | Không khai báo khóa riêng |
| approval_required | BOOLEAN | Không | Không khai báo khóa riêng |
| status | VARCHAR(30) | Không | Không khai báo khóa riêng |
| algorithm_version | VARCHAR(100) | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

learning_tasks

Bảng 4.59. Thuộc tính bảng learning_tasks

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| title | VARCHAR(300) | Không | Không khai báo khóa riêng |
| notes | TEXT | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| due_date | DATE | Có | Không khai báo khóa riêng |
| archived | BOOLEAN | Không | Không khai báo khóa riêng |
| link_kind | VARCHAR(30) | Có | Không khai báo khóa riêng |
| link_id | UUID | Có | Không khai báo khóa riêng |
| version | INTEGER | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

learning_calendar_events

Bảng 4.60. Thuộc tính bảng learning_calendar_events

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| title | VARCHAR(300) | Không | Không khai báo khóa riêng |
| notes | TEXT | Không | Không khai báo khóa riêng |
| start | VARCHAR(40) | Không | Không khai báo khóa riêng |
| end | VARCHAR(40) | Không | Không khai báo khóa riêng |
| tzid | VARCHAR(80) | Không | Không khai báo khóa riêng |
| all_day | BOOLEAN | Không | Không khai báo khóa riêng |
| rrule | VARCHAR(500) | Có | Không khai báo khóa riêng |
| excluded_keys | JSONB | Không | Không khai báo khóa riêng |
| reminders | JSONB | Không | Không khai báo khóa riêng |
| task_id | UUID | Có | FK → learning_tasks.id |
| parent_id | UUID | Có | FK → learning_calendar_events.id |
| occurrence_key | VARCHAR(40) | Có | Không khai báo khóa riêng |
| version | INTEGER | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (occurrence_key, parent_id).

Bảng 4.61. Quan hệ tham chiếu miền hồ sơ người học và quyết định

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| learner_mastery.concept_id → learning_concepts.id | 1 cha / 0..N con | CASCADE |
| learner_mastery.user_id → users.id | 1 cha / 0..N con | CASCADE |
| learner_mastery.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| learning_calendar_events.parent_id → learning_calendar_events.id | 0..1 cha / 0..N con | CASCADE |
| learning_calendar_events.task_id → learning_tasks.id | 0..1 cha / 0..N con | SET NULL |
| learning_calendar_events.user_id → users.id | 1 cha / 0..N con | CASCADE |
| learning_calendar_events.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| learning_concepts.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| learning_goals.user_id → users.id | 1 cha / 0..N con | CASCADE |
| learning_goals.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| learning_observations.concept_id → learning_concepts.id | 0..1 cha / 0..N con | SET NULL |
| learning_observations.user_id → users.id | 1 cha / 0..N con | CASCADE |
| learning_observations.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| learning_tasks.user_id → users.id | 1 cha / 0..N con | CASCADE |
| learning_tasks.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| study_recommendations.decision_id → agent_decisions.id | 0..1 cha / 0..N con | SET NULL |
| study_recommendations.run_id → agent_runs.id | 0..1 cha / 0..N con | SET NULL |
| study_recommendations.user_id → users.id | 1 cha / 0..N con | CASCADE |
| study_recommendations.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.9. Tác vụ học tập và sử dụng AI

Bảng 4.62. Các bảng thuộc miền tác vụ học tập và sử dụng ai

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| jobs | id | created_by → users.id; document_version_id → document_versions.id; workspace_id → workspaces.id |
| study_quiz_sets | id | created_by → users.id; workspace_id → workspaces.id |
| study_flashcard_decks | id | created_by → users.id; workspace_id → workspaces.id |
| study_artifacts | id | created_by → users.id; workspace_id → workspaces.id |
| ai_usage | id | job_id → jobs.id; message_id → messages.id; workspace_id → workspaces.id |
| function_calls | id | message_id → messages.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/781a82ae5bacc759.png)

Hình 4.37. Mô hình dữ liệu miền tác vụ học tập và sử dụng ai: jobs, study_quiz_sets, study_flashcard_decks

![Sơ đồ hoặc giao diện minh họa](assets/report_media/84f084a75418753d.png)

Hình 4.38. Mô hình dữ liệu miền tác vụ học tập và sử dụng ai: study_artifacts, ai_usage, function_calls

jobs

Bảng 4.63. Thuộc tính bảng jobs

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| created_by | UUID | Có | FK → users.id |
| document_version_id | UUID | Có | FK → document_versions.id |
| type | VARCHAR(20) | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| progress | INTEGER | Không | Không khai báo khóa riêng |
| step | VARCHAR(100) | Không | Không khai báo khóa riêng |
| error_message | TEXT | Có | Không khai báo khóa riêng |
| config_json | JSONB | Có | Không khai báo khóa riêng |
| result_json | JSONB | Có | Không khai báo khóa riêng |
| runtime_metadata_json | JSONB | Có | Không khai báo khóa riêng |
| idempotency_key | VARCHAR(100) | Có | Không khai báo khóa riêng |
| celery_task_id | VARCHAR(100) | Có | Không khai báo khóa riêng |
| attempt | INTEGER | Không | Không khai báo khóa riêng |
| max_attempts | INTEGER | Không | Không khai báo khóa riêng |
| started_at | DATETIME | Có | Không khai báo khóa riêng |
| finished_at | DATETIME | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (created_by, idempotency_key, workspace_id).

study_quiz_sets

Bảng 4.64. Thuộc tính bảng study_quiz_sets

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| created_by | UUID | Có | FK → users.id |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| source_mode | VARCHAR(50) | Không | Không khai báo khóa riêng |
| document_ids | ARRAY | Có | Không khai báo khóa riêng |
| questions_json | JSONB | Không | Không khai báo khóa riêng |
| source_chunks_json | JSONB | Có | Không khai báo khóa riêng |
| best_score | INTEGER | Có | Không khai báo khóa riêng |
| last_score | INTEGER | Có | Không khai báo khóa riêng |
| last_total | INTEGER | Có | Không khai báo khóa riêng |
| meta_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

study_flashcard_decks

Bảng 4.65. Thuộc tính bảng study_flashcard_decks

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| created_by | UUID | Có | FK → users.id |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| source_mode | VARCHAR(50) | Không | Không khai báo khóa riêng |
| document_ids | ARRAY | Có | Không khai báo khóa riêng |
| cards_json | JSONB | Không | Không khai báo khóa riêng |
| source_chunks_json | JSONB | Có | Không khai báo khóa riêng |
| meta_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

study_artifacts

Bảng 4.66. Thuộc tính bảng study_artifacts

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| created_by | UUID | Có | FK → users.id |
| artifact_type | VARCHAR(80) | Không | Không khai báo khóa riêng |
| title | VARCHAR(500) | Không | Không khai báo khóa riêng |
| content_markdown | TEXT | Không | Không khai báo khóa riêng |
| source_mode | VARCHAR(50) | Không | Không khai báo khóa riêng |
| document_ids | ARRAY | Có | Không khai báo khóa riêng |
| source_chunks_json | JSONB | Có | Không khai báo khóa riêng |
| meta_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

ai_usage

Bảng 4.67. Thuộc tính bảng ai_usage

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| job_id | UUID | Có | FK → jobs.id |
| message_id | UUID | Có | FK → messages.id |
| provider | VARCHAR(50) | Không | Không khai báo khóa riêng |
| model | VARCHAR(100) | Không | Không khai báo khóa riêng |
| tokens_in | INTEGER | Không | Không khai báo khóa riêng |
| tokens_out | INTEGER | Không | Không khai báo khóa riêng |
| cost_usd | NUMERIC(12, 6) | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

function_calls

Bảng 4.68. Thuộc tính bảng function_calls

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| message_id | UUID | Có | FK → messages.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| function_name | VARCHAR(255) | Không | Không khai báo khóa riêng |
| arguments | JSONB | Không | Không khai báo khóa riêng |
| result | JSONB | Có | Không khai báo khóa riêng |
| status | VARCHAR(50) | Không | Không khai báo khóa riêng |
| error_message | TEXT | Có | Không khai báo khóa riêng |
| execution_time_ms | INTEGER | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.69. Quan hệ tham chiếu miền tác vụ học tập và sử dụng ai

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| ai_usage.job_id → jobs.id | 0..1 cha / 0..N con | SET NULL |
| ai_usage.message_id → messages.id | 0..1 cha / 0..N con | SET NULL |
| ai_usage.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| function_calls.message_id → messages.id | 0..1 cha / 0..N con | SET NULL |
| function_calls.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| jobs.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| jobs.document_version_id → document_versions.id | 0..1 cha / 0..N con | SET NULL |
| jobs.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| study_artifacts.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| study_artifacts.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| study_flashcard_decks.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| study_flashcard_decks.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| study_quiz_sets.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| study_quiz_sets.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.10. Bộ nhớ cá nhân và bằng chứng đồ thị

Bảng 4.70. Các bảng thuộc miền bộ nhớ cá nhân và bằng chứng đồ thị

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| memori_entities | id | workspace_id → workspaces.id |
| memori_entity_facts | id | conversation_id → conversations.id; entity_id → memori_entities.id |
| memori_pending_facts | id | conversation_id → conversations.id; entity_id → memori_entities.id |
| memori_entity_preferences | id | entity_id → memori_entities.id |
| memori_entity_attributes | id | entity_id → memori_entities.id |
| memori_knowledge_graph | id | conversation_id → conversations.id; entity_id → memori_entities.id |
| memori_fact_graph_links | fact_id, graph_id | fact_id → memori_entity_facts.id; graph_id → memori_knowledge_graph.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/6a59a32a4113e289.png)

Hình 4.39. Mô hình dữ liệu miền bộ nhớ cá nhân và bằng chứng đồ thị: memori_entities, memori_entity_facts, memori_pending_facts

![Sơ đồ hoặc giao diện minh họa](assets/report_media/ea8eee64f9b07452.png)

Hình 4.40. Mô hình dữ liệu miền bộ nhớ cá nhân và bằng chứng đồ thị: memori_entity_preferences, memori_entity_attributes, memori_knowledge_graph

![Sơ đồ hoặc giao diện minh họa](assets/report_media/75548ee1be9d4d2d.png)

Hình 4.41. Mô hình dữ liệu miền bộ nhớ cá nhân và bằng chứng đồ thị: memori_fact_graph_links

memori_entities

Bảng 4.71. Thuộc tính bảng memori_entities

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| external_id | VARCHAR(255) | Không | Không khai báo khóa riêng |
| workspace_id | UUID | Có | FK → workspaces.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (external_id, workspace_id).

memori_entity_facts

Bảng 4.72. Thuộc tính bảng memori_entity_facts

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| entity_id | INTEGER | Không | FK → memori_entities.id |
| content | TEXT | Không | Không khai báo khóa riêng |
| content_vi | TEXT | Có | Không khai báo khóa riêng |
| content_en | TEXT | Có | Không khai báo khóa riêng |
| source_language | VARCHAR(10) | Có | Không khai báo khóa riêng |
| content_embedding | BLOB | Có | Không khai báo khóa riêng |
| conversation_id | UUID | Có | FK → conversations.id |
| memory_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| source_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| importance_score | FLOAT | Không | Không khai báo khóa riêng |
| is_pinned | BOOLEAN | Không | Không khai báo khóa riêng |
| importance_before_pin | FLOAT | Có | Không khai báo khóa riêng |
| last_accessed_at | DATETIME | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

memori_pending_facts

Bảng 4.73. Thuộc tính bảng memori_pending_facts

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| entity_id | INTEGER | Không | FK → memori_entities.id |
| conversation_id | UUID | Có | FK → conversations.id |
| content | TEXT | Không | Không khai báo khóa riêng |
| content_vi | TEXT | Có | Không khai báo khóa riêng |
| content_en | TEXT | Có | Không khai báo khóa riêng |
| source_language | VARCHAR(10) | Có | Không khai báo khóa riêng |
| content_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| importance_score | FLOAT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (content_hash, entity_id).

memori_entity_preferences

Bảng 4.74. Thuộc tính bảng memori_entity_preferences

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| entity_id | INTEGER | Không | FK → memori_entities.id |
| category | VARCHAR(100) | Không | Không khai báo khóa riêng |
| preference_key | VARCHAR(100) | Không | Không khai báo khóa riêng |
| preference_value | TEXT | Không | Không khai báo khóa riêng |
| importance_score | FLOAT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

memori_entity_attributes

Bảng 4.75. Thuộc tính bảng memori_entity_attributes

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| entity_id | INTEGER | Không | FK → memori_entities.id |
| category | VARCHAR(100) | Không | Không khai báo khóa riêng |
| attribute_key | VARCHAR(100) | Không | Không khai báo khóa riêng |
| attribute_value | TEXT | Không | Không khai báo khóa riêng |
| importance_score | FLOAT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

memori_knowledge_graph

Bảng 4.76. Thuộc tính bảng memori_knowledge_graph

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| entity_id | INTEGER | Không | FK → memori_entities.id |
| subject_name | VARCHAR(255) | Không | Không khai báo khóa riêng |
| subject_type | VARCHAR(100) | Có | Không khai báo khóa riêng |
| predicate | VARCHAR(255) | Không | Không khai báo khóa riêng |
| object_name | VARCHAR(255) | Không | Không khai báo khóa riêng |
| object_type | VARCHAR(100) | Có | Không khai báo khóa riêng |
| conversation_id | UUID | Có | FK → conversations.id |
| memory_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| source_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| confidence | FLOAT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| valid_at | DATETIME | Có | Không khai báo khóa riêng |
| invalid_at | DATETIME | Có | Không khai báo khóa riêng |
| expired_at | DATETIME | Có | Không khai báo khóa riêng |

memori_fact_graph_links

Bảng 4.77. Thuộc tính bảng memori_fact_graph_links

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| fact_id | INTEGER | Không | PK; FK → memori_entity_facts.id |
| graph_id | INTEGER | Không | PK; FK → memori_knowledge_graph.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.78. Quan hệ tham chiếu miền bộ nhớ cá nhân và bằng chứng đồ thị

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| memori_entities.workspace_id → workspaces.id | 0..1 cha / 0..N con | CASCADE |
| memori_entity_attributes.entity_id → memori_entities.id | 1 cha / 0..N con | CASCADE |
| memori_entity_facts.conversation_id → conversations.id | 0..1 cha / 0..N con | SET NULL |
| memori_entity_facts.entity_id → memori_entities.id | 1 cha / 0..N con | CASCADE |
| memori_entity_preferences.entity_id → memori_entities.id | 1 cha / 0..N con | CASCADE |
| memori_fact_graph_links.fact_id → memori_entity_facts.id | 1 cha / 0..N con | CASCADE |
| memori_fact_graph_links.graph_id → memori_knowledge_graph.id | 1 cha / 0..N con | CASCADE |
| memori_knowledge_graph.conversation_id → conversations.id | 0..1 cha / 0..N con | SET NULL |
| memori_knowledge_graph.entity_id → memori_entities.id | 1 cha / 0..N con | CASCADE |
| memori_pending_facts.conversation_id → conversations.id | 0..1 cha / 0..N con | CASCADE |
| memori_pending_facts.entity_id → memori_entities.id | 1 cha / 0..N con | CASCADE |

### 4.13.11. Phiên và bản ghi xử lý bộ nhớ

Bảng 4.79. Các bảng thuộc miền phiên và bản ghi xử lý bộ nhớ

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| memori_processes | id | workspace_id → workspaces.id |
| memori_process_attributes | id | process_id → memori_processes.id |
| memori_sessions | id | entity_id → memori_entities.id; process_id → memori_processes.id; workspace_id → workspaces.id |
| memori_conversations | id | conversation_id → conversations.id; session_id → memori_sessions.id |
| memori_conversation_messages | id | conversation_id → memori_conversations.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/9e0e41ad4bd3e948.png)

Hình 4.42. Mô hình dữ liệu miền phiên và bản ghi xử lý bộ nhớ: memori_processes, memori_process_attributes, memori_sessions

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8829bfdad37ac1a1.png)

Hình 4.43. Mô hình dữ liệu miền phiên và bản ghi xử lý bộ nhớ: memori_conversations, memori_conversation_messages

memori_processes

Bảng 4.80. Thuộc tính bảng memori_processes

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| external_id | VARCHAR(255) | Không | UNIQUE |
| workspace_id | UUID | Có | FK → workspaces.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (external_id).

memori_process_attributes

Bảng 4.81. Thuộc tính bảng memori_process_attributes

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| process_id | INTEGER | Không | FK → memori_processes.id |
| content | TEXT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

memori_sessions

Bảng 4.82. Thuộc tính bảng memori_sessions

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| uuid | VARCHAR(255) | Không | UNIQUE |
| entity_id | INTEGER | Có | FK → memori_entities.id |
| process_id | INTEGER | Có | FK → memori_processes.id |
| workspace_id | UUID | Có | FK → workspaces.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| last_activity_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (uuid).

memori_conversations

Bảng 4.83. Thuộc tính bảng memori_conversations

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| session_id | INTEGER | Không | FK → memori_sessions.id |
| conversation_id | UUID | Có | FK → conversations.id |
| summary | TEXT | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

memori_conversation_messages

Bảng 4.84. Thuộc tính bảng memori_conversation_messages

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | INTEGER | Không | PK |
| conversation_id | INTEGER | Không | FK → memori_conversations.id |
| role | VARCHAR(50) | Không | Không khai báo khóa riêng |
| message_type | VARCHAR(50) | Có | Không khai báo khóa riêng |
| content | TEXT | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.85. Quan hệ tham chiếu miền phiên và bản ghi xử lý bộ nhớ

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| memori_conversation_messages.conversation_id → memori_conversations.id | 1 cha / 0..N con | CASCADE |
| memori_conversations.conversation_id → conversations.id | 0..1 cha / 0..N con | SET NULL |
| memori_conversations.session_id → memori_sessions.id | 1 cha / 0..N con | CASCADE |
| memori_process_attributes.process_id → memori_processes.id | 1 cha / 0..N con | CASCADE |
| memori_processes.workspace_id → workspaces.id | 0..1 cha / 0..N con | CASCADE |
| memori_sessions.entity_id → memori_entities.id | 0..1 cha / 0..N con | SET NULL |
| memori_sessions.process_id → memori_processes.id | 0..1 cha / 0..N con | SET NULL |
| memori_sessions.workspace_id → workspaces.id | 0..1 cha / 0..N con | CASCADE |

### 4.13.12. Trích xuất và thống kê pattern

Bảng 4.86. Các bảng thuộc miền trích xuất và thống kê pattern

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| extraction_templates | id | created_by → users.id; workspace_id → workspaces.id |
| extraction_results | id | created_by → users.id; document_id → documents.id; template_id → extraction_templates.id; workspace_id → workspaces.id |
| pattern_feedback | id | Không khai báo |
| pattern_metrics | id | Không khai báo |
| routing_adjustments | id | Không khai báo |
| meta_pattern_usage | id | Không khai báo |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/794935e2fdd3e038.png)

Hình 4.44. Mô hình dữ liệu miền trích xuất và thống kê pattern: extraction_templates, extraction_results, pattern_feedback

![Sơ đồ hoặc giao diện minh họa](assets/report_media/2468a10883a447a0.png)

Hình 4.45. Mô hình dữ liệu miền trích xuất và thống kê pattern: pattern_metrics, routing_adjustments, meta_pattern_usage

extraction_templates

Bảng 4.87. Thuộc tính bảng extraction_templates

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| name | VARCHAR(200) | Không | Không khai báo khóa riêng |
| description | TEXT | Có | Không khai báo khóa riêng |
| fields_json | JSONB | Không | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Có | Không khai báo khóa riêng |

extraction_results

Bảng 4.88. Thuộc tính bảng extraction_results

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| template_id | UUID | Không | FK → extraction_templates.id |
| document_id | UUID | Không | FK → documents.id |
| fields_json | JSONB | Không | Không khai báo khóa riêng |
| overall_confidence | FLOAT | Không | Không khai báo khóa riêng |
| fields_extracted | INTEGER | Không | Không khai báo khóa riêng |
| fields_failed | INTEGER | Không | Không khai báo khóa riêng |
| fields_need_review | INTEGER | Không | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

pattern_feedback

Bảng 4.89. Thuộc tính bảng pattern_feedback

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| trace_id | VARCHAR(100) | Không | Không khai báo khóa riêng |
| query_text | TEXT | Không | Không khai báo khóa riêng |
| pattern_used | VARCHAR(100) | Không | Không khai báo khóa riêng |
| query_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| feedback_type | VARCHAR(20) | Không | Không khai báo khóa riêng |
| rating | INTEGER | Có | Không khai báo khóa riêng |
| comment | TEXT | Có | Không khai báo khóa riêng |
| issue_type | VARCHAR(50) | Có | Không khai báo khóa riêng |
| response_text | TEXT | Có | Không khai báo khóa riêng |
| edited_response | TEXT | Có | Không khai báo khóa riêng |
| metadata_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

pattern_metrics

Bảng 4.90. Thuộc tính bảng pattern_metrics

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| pattern_name | VARCHAR(100) | Không | Không khai báo khóa riêng |
| query_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| avg_latency_ms | FLOAT | Không | Không khai báo khóa riêng |
| p50_latency_ms | FLOAT | Không | Không khai báo khóa riêng |
| p95_latency_ms | FLOAT | Không | Không khai báo khóa riêng |
| p99_latency_ms | FLOAT | Không | Không khai báo khóa riêng |
| avg_confidence | FLOAT | Không | Không khai báo khóa riêng |
| success_rate | FLOAT | Không | Không khai báo khóa riêng |
| avg_cost | FLOAT | Không | Không khai báo khóa riêng |
| total_cost | FLOAT | Không | Không khai báo khóa riêng |
| sample_size | INTEGER | Không | Không khai báo khóa riêng |
| time_window_start | DATETIME | Không | Không khai báo khóa riêng |
| time_window_end | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (pattern_name, query_type, time_window_start).

routing_adjustments

Bảng 4.91. Thuộc tính bảng routing_adjustments

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| adjustment_id | VARCHAR(100) | Không | UNIQUE |
| pattern_name | VARCHAR(100) | Không | Không khai báo khóa riêng |
| query_type | VARCHAR(50) | Không | Không khai báo khóa riêng |
| old_priority | FLOAT | Không | Không khai báo khóa riêng |
| new_priority | FLOAT | Không | Không khai báo khóa riêng |
| reason | TEXT | Không | Không khai báo khóa riêng |
| confidence | FLOAT | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| test_percentage | FLOAT | Không | Không khai báo khóa riêng |
| test_start_date | DATETIME | Có | Không khai báo khóa riêng |
| test_end_date | DATETIME | Có | Không khai báo khóa riêng |
| test_results_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (adjustment_id).

meta_pattern_usage

Bảng 4.92. Thuộc tính bảng meta_pattern_usage

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| trace_id | VARCHAR(100) | Không | Không khai báo khóa riêng |
| meta_pattern_id | VARCHAR(100) | Không | Không khai báo khóa riêng |
| query_text | TEXT | Không | Không khai báo khóa riêng |
| patterns_executed | ARRAY | Không | Không khai báo khóa riêng |
| success | BOOLEAN | Không | Không khai báo khóa riêng |
| total_latency_ms | FLOAT | Không | Không khai báo khóa riêng |
| total_cost | FLOAT | Không | Không khai báo khóa riêng |
| confidence | FLOAT | Không | Không khai báo khóa riêng |
| node_metrics_json | JSONB | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.93. Quan hệ tham chiếu miền trích xuất và thống kê pattern

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| extraction_results.created_by → users.id | 0..1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |
| extraction_results.document_id → documents.id | 1 cha / 0..N con | CASCADE |
| extraction_results.template_id → extraction_templates.id | 1 cha / 0..N con | CASCADE |
| extraction_results.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| extraction_templates.created_by → users.id | 0..1 cha / 0..N con | Theo kiểm soát tham chiếu mặc định |
| extraction_templates.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.13. Agent riêng, nhóm và kỹ năng

Bảng 4.94. Các bảng thuộc miền agent riêng, nhóm và kỹ năng

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| agent_definitions | id | owner_id → users.id; workspace_id → workspaces.id |
| agent_config_revisions | id | agent_id,workspace_id → agent_definitions.id,workspace_id; created_by → users.id |
| conversation_agent_memberships | id | added_by → users.id; agent_id,workspace_id → agent_definitions.id,workspace_id; conversation_id,workspace_id → conversations.id,workspace_id |
| conversation_agent_groups | conversation_id | conversation_id,workspace_id → conversations.id,workspace_id; owner_id → users.id |
| agent_skills | id | owner_id → users.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/e1dea18cce7b7bce.png)

Hình 4.46. Mô hình dữ liệu miền agent riêng, nhóm và kỹ năng: agent_definitions, agent_config_revisions, conversation_agent_memberships

![Sơ đồ hoặc giao diện minh họa](assets/report_media/67138e51ddd11a65.png)

Hình 4.47. Mô hình dữ liệu miền agent riêng, nhóm và kỹ năng: conversation_agent_groups, agent_skills

agent_definitions

Bảng 4.95. Thuộc tính bảng agent_definitions

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| owner_id | UUID | Không | FK → users.id |
| name | VARCHAR(100) | Không | Không khai báo khóa riêng |
| description | VARCHAR(1000) | Không | Không khai báo khóa riêng |
| icon | VARCHAR(30) | Không | Không khai báo khóa riêng |
| appearance_json | JSONB | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| current_revision | INTEGER | Không | Không khai báo khóa riêng |
| config_json | JSONB | Không | Không khai báo khóa riêng |
| cloned_from_id | UUID | Có | Không khai báo khóa riêng |
| cloned_from_revision | INTEGER | Có | Không khai báo khóa riêng |
| deleted_at | DATETIME | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (id, workspace_id).

agent_config_revisions

Bảng 4.96. Thuộc tính bảng agent_config_revisions

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| agent_id | UUID | Không | FK → agent_definitions.id |
| workspace_id | UUID | Không | FK → agent_definitions.workspace_id |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| snapshot_json | JSONB | Không | Không khai báo khóa riêng |
| created_by | UUID | Có | FK → users.id |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (agent_id, revision).

conversation_agent_memberships

Bảng 4.97. Thuộc tính bảng conversation_agent_memberships

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| conversation_id | UUID | Không | FK → conversations.id |
| agent_id | UUID | Không | FK → agent_definitions.id |
| workspace_id | UUID | Không | FK → agent_definitions.workspace_id; FK → conversations.workspace_id |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| version | INTEGER | Không | Không khai báo khóa riêng |
| added_by | UUID | Có | FK → users.id |
| added_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (agent_id, conversation_id).

conversation_agent_groups

Bảng 4.98. Thuộc tính bảng conversation_agent_groups

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| conversation_id | UUID | Không | PK; FK → conversations.id |
| workspace_id | UUID | Không | FK → conversations.workspace_id |
| owner_id | UUID | Không | FK → users.id |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| config_json | JSONB | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

agent_skills

Bảng 4.99. Thuộc tính bảng agent_skills

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → workspaces.id |
| owner_id | UUID | Không | FK → users.id |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| markdown | TEXT | Không | Không khai báo khóa riêng |
| deleted_at | DATETIME | Có | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

Bảng 4.100. Quan hệ tham chiếu miền agent riêng, nhóm và kỹ năng

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| agent_config_revisions.agent_id,workspace_id → agent_definitions.id,workspace_id | 1 cha / 0..N con | CASCADE |
| agent_config_revisions.created_by → users.id | 0..1 cha / 0..N con | SET NULL |
| agent_definitions.owner_id → users.id | 1 cha / 0..N con | CASCADE |
| agent_definitions.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| agent_skills.owner_id → users.id | 1 cha / 0..N con | CASCADE |
| agent_skills.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| conversation_agent_groups.conversation_id,workspace_id → conversations.id,workspace_id | 1 cha / 0..N con | CASCADE |
| conversation_agent_groups.owner_id → users.id | 1 cha / 0..N con | CASCADE |
| conversation_agent_memberships.added_by → users.id | 0..1 cha / 0..N con | SET NULL |
| conversation_agent_memberships.agent_id,workspace_id → agent_definitions.id,workspace_id | 1 cha / 0..N con | CASCADE |
| conversation_agent_memberships.conversation_id,workspace_id → conversations.id,workspace_id | 1 cha / 0..N con | CASCADE |

### 4.13.14. Bộ nhớ Agent và nhóm có duyệt

Bảng 4.101. Các bảng thuộc miền bộ nhớ agent và nhóm có duyệt

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| agent_memory_entries | id | agent_id,workspace_id → agent_definitions.id,workspace_id; conversation_id,workspace_id → conversations.id,workspace_id; owner_id → users.id; workspace_id → workspaces.id |
| agent_memory_audit | id | entry_id → agent_memory_entries.id |
| agent_memory_embeddings | entry_id | entry_id → agent_memory_entries.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/9694aface72a6b99.png)

Hình 4.48. Mô hình dữ liệu miền bộ nhớ agent và nhóm có duyệt: agent_memory_entries, agent_memory_audit, agent_memory_embeddings

agent_memory_entries

Bảng 4.102. Thuộc tính bảng agent_memory_entries

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK → agent_definitions.workspace_id; FK → conversations.workspace_id; FK → workspaces.id |
| owner_id | UUID | Không | FK → users.id |
| agent_id | UUID | Có | FK → agent_definitions.id |
| conversation_id | UUID | Có | FK → conversations.id |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| status | VARCHAR(20) | Không | Không khai báo khóa riêng |
| content | TEXT | Không | Không khai báo khóa riêng |
| content_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| provenance_json | JSONB | Không | Không khai báo khóa riêng |
| expires_at | DATETIME | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

agent_memory_audit

Bảng 4.103. Thuộc tính bảng agent_memory_audit

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| entry_id | UUID | Không | FK → agent_memory_entries.id |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| action | VARCHAR(20) | Không | Không khai báo khóa riêng |
| content_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| snapshot_json | JSONB | Không | Không khai báo khóa riêng |
| occurred_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (entry_id, revision).

agent_memory_embeddings

Bảng 4.104. Thuộc tính bảng agent_memory_embeddings

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| entry_id | UUID | Không | PK; FK → agent_memory_entries.id |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| content_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| model_key | VARCHAR(250) | Không | Không khai báo khóa riêng |
| embedding | VECTOR(768) | Không | Không khai báo khóa riêng |
| entities_json | JSONB | Không | Không khai báo khóa riêng |

Bảng 4.105. Quan hệ tham chiếu miền bộ nhớ agent và nhóm có duyệt

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| agent_memory_audit.entry_id → agent_memory_entries.id | 1 cha / 0..N con | CASCADE |
| agent_memory_embeddings.entry_id → agent_memory_entries.id | 1 cha / 0..1 con | CASCADE |
| agent_memory_entries.agent_id,workspace_id → agent_definitions.id,workspace_id | 0..1 cha / 0..N con | CASCADE |
| agent_memory_entries.conversation_id,workspace_id → conversations.id,workspace_id | 0..1 cha / 0..N con | CASCADE |
| agent_memory_entries.owner_id → users.id | 1 cha / 0..N con | CASCADE |
| agent_memory_entries.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.15. Sổ tay và hội thoại theo trang

Bảng 4.106. Các bảng thuộc miền sổ tay và hội thoại theo trang

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| notebook_assistant_threads | id | owner_id → users.id; workspace_id → workspaces.id |
| notebook_assistant_turns | id | thread_id → notebook_assistant_threads.id |
| notebook_edit_proposals | id | thread_id → notebook_assistant_threads.id; turn_id → notebook_assistant_turns.id |
| notebook_page_states | id | owner_id → users.id; workspace_id → workspaces.id |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/7d22a350530d79af.png)

Hình 4.49. Mô hình dữ liệu miền sổ tay và hội thoại theo trang: notebook_assistant_threads, notebook_assistant_turns

![Sơ đồ hoặc giao diện minh họa](assets/report_media/21655b9d96d19c95.png)

Hình 4.50. Mô hình dữ liệu miền sổ tay và hội thoại theo trang: notebook_edit_proposals, notebook_page_states

notebook_assistant_threads

Bảng 4.107. Thuộc tính bảng notebook_assistant_threads

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| owner_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| page_key | VARCHAR(42) | Không | Không khai báo khóa riêng |
| is_default | BOOLEAN | Không | Không khai báo khóa riêng |
| title | VARCHAR(120) | Không | Không khai báo khóa riêng |
| revision | BIGINT | Không | Không khai báo khóa riêng |
| reset_revision | BIGINT | Không | Không khai báo khóa riêng |
| page_hash | VARCHAR(64) | Có | Không khai báo khóa riêng |
| summary_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |

notebook_assistant_turns

Bảng 4.108. Thuộc tính bảng notebook_assistant_turns

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_message_id | UUID | Không | Không khai báo khóa riêng |
| thread_id | UUID | Không | FK → notebook_assistant_threads.id |
| revision | BIGINT | Không | Không khai báo khóa riêng |
| idempotency_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| request_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| question | TEXT | Có | Không khai báo khóa riêng |
| answer | TEXT | Có | Không khai báo khóa riêng |
| page_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| model | VARCHAR(200) | Không | Không khai báo khóa riêng |
| provider | VARCHAR(200) | Không | Không khai báo khóa riêng |
| evidence_json | JSONB | Không | Không khai báo khóa riêng |
| attached_image | TEXT | Có | Không khai báo khóa riêng |
| attachment_hash | VARCHAR(64) | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (idempotency_hash, thread_id); (revision, thread_id).

notebook_edit_proposals

Bảng lưu đề xuất chỉnh sửa thuộc lớp tương thích dữ liệu; giao diện trợ lý hiện tại sử dụng chèn, sao chép và xuất, không mở lại bảng duyệt đề xuất cũ.

Bảng 4.109. Thuộc tính bảng notebook_edit_proposals

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| thread_id | UUID | Không | FK → notebook_assistant_threads.id |
| turn_id | UUID | Không | FK → notebook_assistant_turns.id |
| request_key | VARCHAR(64) | Không | Không khai báo khóa riêng |
| request_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| operation | VARCHAR(12) | Không | Không khai báo khóa riêng |
| base_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| start | INTEGER | Không | Không khai báo khóa riêng |
| end | INTEGER | Không | Không khai báo khóa riêng |
| original | TEXT | Không | Không khai báo khóa riêng |
| replacement | TEXT | Không | Không khai báo khóa riêng |
| artifact_json | JSONB | Không | Không khai báo khóa riêng |
| status | VARCHAR(12) | Không | Không khai báo khóa riêng |
| result_hash | VARCHAR(64) | Có | Không khai báo khóa riêng |
| created_at | DATETIME | Không | Không khai báo khóa riêng |
| resolved_at | DATETIME | Có | Không khai báo khóa riêng |

Ràng buộc duy nhất: (request_key, thread_id).

notebook_page_states

Bảng 4.110. Thuộc tính bảng notebook_page_states

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| owner_id | UUID | Không | FK → users.id |
| workspace_id | UUID | Không | FK → workspaces.id |
| page_key | VARCHAR(42) | Không | Không khai báo khóa riêng |
| revision | INTEGER | Không | Không khai báo khóa riêng |
| page_hash | VARCHAR(64) | Không | Không khai báo khóa riêng |
| anchors_json | JSONB | Không | Không khai báo khóa riêng |
| promotion_json | JSONB | Không | Không khai báo khóa riêng |

Ràng buộc duy nhất: (owner_id, page_key, workspace_id).

Bảng 4.111. Quan hệ tham chiếu miền sổ tay và hội thoại theo trang

| Quan hệ | Bội số | Khi xóa cha |
|---|---|---|
| notebook_assistant_threads.owner_id → users.id | 1 cha / 0..N con | CASCADE |
| notebook_assistant_threads.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |
| notebook_assistant_turns.thread_id → notebook_assistant_threads.id | 1 cha / 0..N con | CASCADE |
| notebook_edit_proposals.thread_id → notebook_assistant_threads.id | 1 cha / 0..N con | CASCADE |
| notebook_edit_proposals.turn_id → notebook_assistant_turns.id | 1 cha / 0..N con | CASCADE |
| notebook_page_states.owner_id → users.id | 1 cha / 0..N con | CASCADE |
| notebook_page_states.workspace_id → workspaces.id | 1 cha / 0..N con | CASCADE |

### 4.13.16. Quan sát thực thi

Bảng 4.112. Các bảng thuộc miền quan sát thực thi

| Bảng | Khóa chính | Khóa ngoại từ bảng này |
|---|---|---|
| ai_execution_alerts | alert_key | Không khai báo |
| ai_execution_instances | instance_id | Không khai báo |
| ai_execution_maintenance | key | Không khai báo |
| ai_execution_spans | span_id | Không khai báo |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/99b94d97359a69dc.png)

Hình 4.51. Mô hình dữ liệu miền quan sát thực thi: ai_execution_alerts, ai_execution_instances, ai_execution_maintenance

![Sơ đồ hoặc giao diện minh họa](assets/report_media/b8789aef8ef58530.png)

Hình 4.52. Mô hình dữ liệu miền quan sát thực thi: ai_execution_spans

ai_execution_alerts

Bảng 4.113. Thuộc tính bảng ai_execution_alerts

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| alert_key | VARCHAR(120) | Không | PK |
| window_start | DATETIME | Không | Không khai báo khóa riêng |
| surface | VARCHAR(16) | Không | Không khai báo khóa riêng |
| operation | VARCHAR(16) | Không | Không khai báo khóa riêng |
| kind | VARCHAR(24) | Không | Không khai báo khóa riêng |
| observed | FLOAT | Không | Không khai báo khóa riêng |
| threshold | FLOAT | Không | Không khai báo khóa riêng |
| sample_count | INTEGER | Không | Không khai báo khóa riêng |
| acknowledged_at | DATETIME | Có | Không khai báo khóa riêng |

ai_execution_instances

Bảng 4.114. Thuộc tính bảng ai_execution_instances

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| instance_id | VARCHAR(32) | Không | PK |
| last_seen_at | DATETIME | Không | Không khai báo khóa riêng |
| queued | INTEGER | Không | Không khai báo khóa riêng |
| dropped | BIGINT | Không | Không khai báo khóa riêng |
| write_failures | BIGINT | Không | Không khai báo khóa riêng |

ai_execution_maintenance

Bảng 4.115. Thuộc tính bảng ai_execution_maintenance

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| key | VARCHAR(16) | Không | PK |
| updated_at | DATETIME | Không | Không khai báo khóa riêng |
| spans_deleted | BIGINT | Không | Không khai báo khóa riêng |
| alerts_deleted | BIGINT | Không | Không khai báo khóa riêng |
| instances_deleted | BIGINT | Không | Không khai báo khóa riêng |

ai_execution_spans

Bảng 4.116. Thuộc tính bảng ai_execution_spans

| Thuộc tính | Kiểu dữ liệu | NULL | Khóa / tham chiếu |
|---|---|---|---|
| span_id | VARCHAR(32) | Không | PK |
| trace_id | VARCHAR(36) | Không | Không khai báo khóa riêng |
| parent_span_id | VARCHAR(32) | Có | Không khai báo khóa riêng |
| instance_id | VARCHAR(32) | Không | Không khai báo khóa riêng |
| surface | VARCHAR(16) | Không | Không khai báo khóa riêng |
| operation | VARCHAR(16) | Không | Không khai báo khóa riêng |
| status | VARCHAR(16) | Không | Không khai báo khóa riêng |
| error_code | VARCHAR(24) | Không | Không khai báo khóa riêng |
| started_at | DATETIME | Không | Không khai báo khóa riêng |
| finished_at | DATETIME | Có | Không khai báo khóa riêng |
| duration_ms | FLOAT | Có | Không khai báo khóa riêng |

### 4.13.17. Toàn vẹn, dữ liệu linh hoạt và vòng đời

CASCADE áp dụng cho dữ liệu phụ thuộc có cùng vòng đời; SET NULL giữ lịch sử khi tham chiếu không còn bắt buộc. Chỉ mục duy nhất có điều kiện và điều kiện trạng thái bổ sung cho khóa chính/khóa ngoại. Các cấu trúc JSONB lưu kế hoạch, bằng chứng và thông tin phiên bản; tầng dịch vụ xác minh phạm vi cùng tính hợp lệ khi đọc hoặc công bố. Hạn mức lưu trữ và chính sách xóa cần được xét đồng thời cho dữ liệu quan hệ, tệp, cache và chỉ mục, không chỉ cho một hàng dữ liệu.

## 4.14. Kiến trúc Agent riêng và nhóm Agent

### 4.14.1. Danh tính, cấu hình và phiên thực thi

Agent riêng là trợ lý có định danh, chỉ dẫn, mô hình, kỹ năng, quyền công cụ và bộ nhớ theo phạm vi. Cấu hình được quản lý theo phiên bản. Khi nhận yêu cầu, máy chủ xác định phiên bản áp dụng cùng danh sách nguồn có quyền, thay vì cho phép mô hình tự khai báo quyền từ nội dung hội thoại. Thay đổi cấu hình hoặc tư cách thành viên trong lúc chạy được phát hiện trước các hành động tiếp theo và trước khi công bố.

Một lượt yêu cầu có bản ghi thực thi gốc. Mỗi tác tử tham gia có bản ghi hoạt động riêng, gắn với lượt gốc nhưng không dùng chung đối tượng lịch sử có thể bị ghi đồng thời. Đối với Agent riêng, chính tác tử nhận yêu cầu quyết định công cụ nào cần gọi; không có trưởng nhóm đứng trước quyết định từng thao tác. Khi hoạt động trong nhóm, tác tử giữ danh tính và quyền của mình, đồng thời nhận mục tiêu công việc được giao.

Kỹ năng là nội dung hướng dẫn phương pháp: cách phân tích, khuôn đầu ra và tiêu chí tự kiểm. Kỹ năng không cấp thêm quyền công cụ. Một hướng dẫn yêu cầu đọc tệp không thể làm tác tử đọc được tệp ngoài phạm vi; tên công cụ xuất hiện trong lời nhắc cũng không tạo quyền thực thi. Ranh giới này cho phép tái sử dụng kỹ năng mà không đồng nhất chỉ dẫn với cơ chế bảo mật.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/1cd3c8b61818d0ea.png)

Hình 4.53. Vòng lặp độc lập của Agent riêng

### 4.14.2. Một chu kỳ lựa chọn hành động

Ở đầu chu kỳ, tác tử nhận nhiệm vụ, mục tiêu gốc, ngữ cảnh hợp lệ, kết quả công cụ trước đó và hạn mức còn lại. Mô hình trả về một hành động có cấu trúc. Bộ thực thi kiểm tra loại hành động, tham số và quyền; chỉ hành động hợp lệ mới được chuyển đến công cụ. Kết quả công cụ được chuẩn hóa và bổ sung vào lịch sử riêng, sau đó tác tử quyết định bước tiếp theo.

Một chu kỳ điển hình gồm đọc yêu cầu, tìm nguồn, đọc đoạn trích hoặc ảnh cần thiết, kiểm tra thông tin còn thiếu và soạn kết quả. Mô hình có thể kết thúc sớm khi đủ dữ liệu hoặc hỏi làm rõ khi đầu vào chưa xác định. Hệ thống không yêu cầu mọi tác tử phải gọi mọi công cụ hay phải dùng hết số bước cho phép. Lựa chọn hành động là động, nhưng tập hành động và điều kiện phát hành do máy chủ kiểm soát.

Các công cụ đọc nguồn trả về bằng chứng có xuất xứ. Công cụ tạo sản phẩm có quy trình chuẩn bị, kiểm tra và lưu riêng. Kết quả công cụ lỗi được giữ như trạng thái cần xử lý, không tự biến thành bằng chứng cho câu trả lời. Khi hết thời gian, token hoặc quyền bị thu hồi, vòng lặp dừng theo trạng thái tương ứng.

### 4.14.3. Trưởng nhóm nhận yêu cầu và lập công việc

Trong hội thoại nhóm thông thường, trưởng nhóm nhận yêu cầu trước. Nó xác định mục tiêu, các phần việc cần thực hiện và đầu ra mong đợi. Trưởng nhóm có thể tự đọc nguồn để làm rõ nhiệm vụ, trả lời trực tiếp nếu không cần chia việc hoặc tạo nhiều công việc. Nếu người dùng chỉ đích danh thành viên hợp lệ, thành viên đó có thể nhận yêu cầu trực tiếp; không phải mọi tin nhắn đều bắt buộc mở đầu bằng một kế hoạch phân công của trưởng nhóm.

Một công việc chứa khóa nhận diện, tiêu đề, mô tả nhiệm vụ, đầu ra mong đợi, người nhận và các công việc phụ thuộc. Khi nhận kế hoạch, máy chủ kiểm tra khóa trùng, người nhận không hợp lệ, phụ thuộc không tồn tại, chu trình và giới hạn giao việc. Kế hoạch không hợp lệ bị từ chối trước khi khởi động thành viên. Các yêu cầu mô tả chung trong văn bản không thay thế bản ghi công việc có cấu trúc.

Ví dụ, yêu cầu phân tích đặc tả thư viện có thể được tách thành ba việc: chuyên viên yêu cầu xác định quy tắc mượn; chuyên viên dữ liệu đối chiếu quan hệ bản sao và phiếu mượn; người kiểm tra đánh giá các trường hợp biên sau khi nhận hai kết quả trước. Ví dụ này mô tả cấu trúc phân công, không hàm ý ba việc luôn hoàn thành trong mọi ngân sách.

### 4.14.4. Bảng nhiệm vụ chung và cơ chế lập lịch

Bảng nhiệm vụ là trạng thái nghiệp vụ dùng chung. Một công việc có thể chờ, đang thực hiện, hoàn tất, lỗi hoặc được hoãn theo vòng đời lượt chạy. Mỗi lần nhận việc tạo một lần thực hiện, gắn tác tử, thời hạn và quyền giữ xử lý. Cơ sở dữ liệu bảo vệ điều kiện một công việc chỉ có tối đa một lần thực hiện đang hoạt động.

Bộ lập lịch chỉ giao công việc khi các phụ thuộc đã hoàn tất, thành viên phù hợp đang rảnh và ngân sách đủ. Một thành viên không đồng thời nhận hai công việc. Việc chỉ định người nhận khiến công việc phải chờ đúng thành viên; việc không chỉ định cho phép bộ lập lịch chọn thành viên rảnh phù hợp. Số nhánh đồng thời không cố định là hai và cũng không mặc nhiên bằng toàn bộ số thành viên.

Khi một công việc hoàn tất, các phụ thuộc đủ điều kiện có thể được mở ngay, không phải đợi mọi công việc cùng đợt kết thúc. Cách lập lịch theo kết quả đến trước làm giảm hàng rào chờ không cần thiết. Nó vẫn chịu giới hạn số lần giao việc và ngân sách chung; không tạo một chuỗi tác tử nền không có điểm dừng.

Bảng 4.117. Minh họa thứ tự công việc có phụ thuộc

| Thời điểm logic | Trưởng nhóm | Thành viên phân tích | Thành viên dữ liệu | Bộ lập lịch |
|---|---|---|---|---|
| Bắt đầu | Xác định mục tiêu và tạo công việc | Chưa nhận | Chưa nhận | Kiểm kế hoạch và hạn mức |
| Hai việc độc lập sẵn sàng | Theo dõi hoặc đọc nguồn cần thiết | Phân tích quy tắc | Đối chiếu mô hình dữ liệu | Nhận quyền thực hiện riêng |
| Việc phân tích hoàn tất | Nhận kết quả công khai | Có thể nhận việc tiếp | Tiếp tục công việc đang giữ | Mở phụ thuộc đã đủ điều kiện |
| Các kết quả cần thiết đã có | Kiểm thiếu sót và tổng hợp | Trả kết quả được giao | Trả kết quả được giao | Không còn công việc bắt buộc đang chạy |
| Kết thúc | Công bố đáp án hoặc giới hạn rõ ràng | Không tự phát sinh lượt mới | Không tự phát sinh lượt mới | Đóng trạng thái theo kết quả thực |

### 4.14.5. Thành viên tự thực hiện và trả kết quả

Mỗi thành viên chạy vòng lặp công cụ của chính mình. Nó đọc nhiệm vụ, kết quả phụ thuộc đã công bố, các nguồn được phép và thông điệp liên quan, rồi tự chọn cách thực hiện. Trưởng nhóm không cần duyệt từng truy vấn hoặc từng đoạn đọc của thành viên. Mức độc lập này khác việc trưởng nhóm gọi một công cụ và tự soạn mọi vai trò trong cùng câu trả lời.

Kết quả được gắn đúng công việc và danh tính người thực hiện. Bằng chứng và trích dẫn tiếp tục qua chính sách kiểm tra; phản hồi không được xem là kết quả của công việc khác chỉ vì nội dung gần giống. Bản ghi kết quả, trạng thái hoàn tất và sự kiện công khai được lưu theo ranh giới giao dịch. Phụ thuộc không được mở từ một thông báo tiến trình đơn thuần.

Thành viên chỉ trả phần việc được giao, các căn cứ và giới hạn liên quan. Nó không tự tạo nhóm con hoặc phân việc tiếp cho một cây tác tử mới. Các tác tử có thể hỏi hoặc cung cấp thông tin cho nhau qua hộp thư công khai; mỗi thông điệp có người gửi và người nhận xác định. Cú pháp nhắc tên giúp người dùng theo dõi giao tiếp, không cấp quyền truy cập dữ liệu của người được nhắc.

### 4.14.6. Phạm vi chia sẻ và bộ nhớ

Ngữ cảnh nhóm gồm yêu cầu công khai, phân công, kết quả đã công bố và trao đổi cùng hội thoại. Lịch sử hành động riêng, tham số công cụ riêng và bộ nhớ cá nhân của thành viên không tự động được hợp nhất. Quyền đọc học liệu tiếp tục được kiểm theo người dùng và tác tử đang thực thi; nhóm không tạo phép hợp mọi quyền của các thành viên.

Bộ nhớ nhóm lưu các nội dung được xác nhận trong phạm vi nhóm; bộ nhớ Agent riêng thuộc phạm vi tác tử tương ứng. Các thao tác thêm hoặc hợp nhất ký ức cần điều kiện xác nhận và có lịch sử thay đổi. Tóm tắt hội thoại, ký ức và kết quả công khai hỗ trợ tiếp nối, nhưng dữ kiện factual vẫn phải được đối chiếu bằng chứng còn hiệu lực khi yêu cầu đòi hỏi nguồn.

### 4.14.7. Ngân sách chung và tổng hợp của trưởng nhóm

Lượt gốc có ngân sách chung, mặc định 64.000 token đầu vào, 10.000 token đầu ra, tám bước, tám lần gọi công cụ và thời hạn 240 giây. Các giới hạn có thể được ràng buộc thêm theo yêu cầu và cấu hình hợp lệ. Từng thành viên nhận phần dự trù riêng; phần đã dành cho thành viên khác không được cấp lại. Chi phí đọc nguồn, chọn hành động và kiểm chứng đều được tính, không chỉ chi phí sinh đáp án cuối.

Trước khi khởi động thành viên, bộ lập lịch dự trù kích thước ngữ cảnh và giữ phần ngân sách cho trưởng nhóm tổng hợp. Khi công việc kết thúc, phần chưa sử dụng được đối chiếu và hoàn lại trong lượt chung. Tuy vậy, số liệu sử dụng thực tế của nhà cung cấp có thể khác ước lượng; cơ chế dự trù không bảo đảm mọi kế hoạch dài đều hoàn thành.

Trưởng nhóm nhận kết quả đã được kiểm tra, xem phần còn thiếu và tổng hợp theo mục tiêu ban đầu. Nó không cần làm lại từng công việc của thành viên, nhưng vẫn chịu trách nhiệm về tính nhất quán của bản tổng hợp và việc nêu giới hạn. Không được công bố một đáp án hoàn tất trong khi các công việc bắt buộc còn chờ hoặc đang chạy. Nếu ngân sách không đủ, hệ thống phân biệt bàn giao phần đã có với hoàn tất toàn bộ yêu cầu.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/0469317fe22816f2.png)

Hình 4.54. Phân công, thực thi độc lập và tổng hợp của nhóm Agent

### 4.14.8. Cách quan sát nhiệm vụ trên giao diện

Tab Nhiệm vụ nằm trong hồ sơ nhóm. Người dùng chọn lượt yêu cầu để xem mục tiêu, người điều phối, các phân công, người nhận, phụ thuộc, tiến trình và kết quả. Dữ liệu được dựng từ trạng thái cùng các thông điệp công khai đã lưu, không phải bản mô tả riêng do giao diện suy đoán.

Trạng thái lịch sử phải phản ánh kết thúc thực tế: công việc đã hoàn tất không tiếp tục hiển thị như đang chạy; yêu cầu hết ngân sách được đánh dấu cần tiếp tục thay vì đã trả lời. Kết quả từng công việc và đáp án chung là hai cấp quan sát khác nhau. Việc một tác tử trả được nội dung không đủ để xem toàn bộ lượt nhóm đã thành công.

## 4.15. Trợ lý Sổ tay theo trang và theo đoạn

### 4.15.1. Đơn vị ngữ cảnh của Sổ tay

Trợ lý Sổ tay hỗ trợ đọc, giải thích và tổng hợp trong lúc người dùng biên soạn ghi chú. Đơn vị tương tác là trang và luồng trao đổi thuộc trang. Máy chủ kiểm người sở hữu, không gian làm việc, định danh trang, phiên bản và mã nội dung. Lịch sử trợ lý không được nhập chung với hội thoại Chat hoặc với một trang khác chỉ vì cùng chủ đề.

Một trang có thể có nhiều luồng trao đổi. Luồng mặc định và các luồng bổ sung giúp tách các mục tiêu như giải thích khái niệm, đối chiếu nguồn hoặc biên soạn. Khi đổi trang hay luồng, giao diện tải đúng lịch sử đã lưu. Đọc lịch sử không phải yêu cầu sinh mới và không được tạo thêm chi phí mô hình chỉ để mở lại một câu trả lời.

### 4.15.2. Nguồn, vùng chọn và neo nội dung

Người dùng có thể hỏi về nội dung trang, đoạn đang chọn hoặc các học liệu đã gắn. Đoạn bôi đen được gửi cùng thông tin neo để xác định chính xác phần đang bàn luận. Neo gồm ngữ cảnh đủ để kiểm trang và vị trí, thay vì chỉ giữ một chuỗi trích rời không biết xuất phát từ đâu. Khi nội dung đổi, hệ thống xác minh lại neo trước thao tác phụ thuộc vị trí.

Nội dung trang giúp hiểu câu hỏi nhưng không mặc nhiên trở thành nguồn học thuật độc lập. Với câu hỏi cần học liệu, trợ lý dùng dịch vụ truy hồi và kiểm bằng chứng chung. Các trích dẫn được lưu theo lượt trao đổi và giữ khả năng mở nguồn. Chế độ chỉ hỏi trang không được tự ý mở rộng sang toàn bộ kho hoặc ký ức riêng của người dùng.

### 4.15.3. Sinh, lưu và thao tác với câu trả lời

Trợ lý tạo câu trả lời trong phạm vi trang, nguồn và mô hình được chọn. Cặp câu hỏi–đáp án được lưu với phiên bản luồng và thông tin bằng chứng. Khóa chống trùng bảo vệ thao tác gửi lại; cập nhật phiên bản có điều kiện ngăn hai thao tác ghi ghi đè nhau. Một yêu cầu thất bại không được lưu như cặp trao đổi đã hoàn tất.

Người dùng có thể sao chép, xuất hoặc chèn câu trả lời vào trang. Chèn là thao tác do người dùng chủ động, không phải quyền chỉnh sửa nền của trợ lý. Nếu trang đã thay đổi từ khi tạo đáp án, giao diện yêu cầu xác nhận theo nội dung hiện tại. Sản phẩm không cung cấp bảng đề xuất sửa nhiều bước như một điều kiện sử dụng bắt buộc.

Khả năng tạo tệp phục vụ xuất nội dung là thao tác theo yêu cầu. Kho tệp không thay thế cấu trúc trang hoặc nguồn học liệu. Quyền xem và tải tệp được kiểm theo người tạo, trang và nguồn liên quan; không cho phép truy cập chéo lịch sử của người khác.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/bc157a55d4b22f9b.png)

Hình 4.55. Phạm vi trang, bằng chứng và lịch sử của Trợ lý Sổ tay

## 4.16. Hủy, chờ duyệt và phục hồi có giới hạn

### 4.16.1. Dừng và chỉnh sửa câu hỏi

Dừng là yêu cầu hủy một lượt cụ thể. Máy chủ kiểm chủ thể, đặt dấu hủy và ngăn công bố kết quả đến muộn. Giao diện kết thúc trạng thái chờ theo xác nhận hoặc trạng thái đã lưu, không chỉ dựa vào việc đóng kết nối mạng. Khi lượt vừa hoàn tất trước yêu cầu dừng, hệ thống giữ kết quả đã commit thay vì xóa nó theo phản hồi chậm của trình duyệt.

Chỉnh sửa câu hỏi là thay thế một nhánh hội thoại có kiểm soát. Hệ thống xác định điểm cắt lịch sử, chuẩn bị nhánh mới và chỉ công bố thay thế khi điều kiện giao dịch thỏa mãn. Kết quả của nhánh cũ không được trộn vào nhánh mới. Tệp, trích dẫn và thao tác phát sinh phải giữ liên kết đúng với thông điệp sinh ra chúng.

### 4.16.2. Duyệt hành động trước tác dụng phụ

Quyền công cụ và sự đồng ý thực hiện một hành động là hai điều kiện riêng. Một tác tử có quyền tạo sản phẩm học tập vẫn có thể phải dừng chờ người dùng duyệt hành động cụ thể. Yêu cầu duyệt khóa nội dung, tham số, mô hình, nguồn và phiên bản áp dụng; quyết định sau đó phải khớp với nội dung đã trình bày.

Chấp thuận một yêu cầu không mở mọi công cụ hoặc mọi hành động tương lai. Từ chối được áp dụng cho lượt gốc để tránh đổi tham số hoặc nhờ thành viên khác thực hiện lại cùng tác dụng phụ. Quyết định được xác thực bằng định danh, phiên bản và dấu chống lặp, không suy ra từ một câu trả lời văn bản có chữ đồng ý.

### 4.16.3. Điểm chờ, thời hạn và phục hồi

Tác tử có thể lưu điểm chờ khi cần làm rõ và lượt đã ở trạng thái đủ điều kiện. Câu trả lời tiếp theo của người dùng được kiểm phạm vi, phiên bản và thời hạn trước khi nối lại tác tử với phần ngân sách còn lại. Không được xem mỗi lần tiếp tục là một lần cấp lại toàn bộ hạn mức.

Phục hồi sau gián đoạn là hữu hạn và có điều kiện. Kết quả đã commit được giữ; thao tác ghi không rõ đã thực hiện hay chưa không được tự phát lại. Với công việc đọc đủ điều kiện, máy chủ có thể tạo lần thực hiện mới theo quyền giữ xử lý và xác nhận cần thiết. Khi nguồn, quyền hoặc cấu hình thay đổi, điểm chờ cũ không còn được dùng như thể đầu vào vẫn giống trước.

Cơ chế lưu bền giúp tránh thất lạc trạng thái, nhưng không đồng nghĩa tác tử được tự động chạy nền vô thời hạn. Tác vụ Study có hàng đợi riêng sau khi giao dịch được chấp nhận; đó là vòng đời khác với nhóm tác tử đang trả lời một yêu cầu tương tác.

## 4.17. Dữ liệu và ranh giới lưu trữ

PostgreSQL là nguồn chuẩn cho quyền, trạng thái nghiệp vụ, phiên bản, run, task và kết quả. MinIO giữ bytes và sản phẩm; Neo4j/LightRAG phục vụ đồ thị; Redis giữ cache và các hàng đợi riêng. Không có giao dịch phân tán nguyên tử qua ba kho. Việc công bố dùng phiên bản, fence, idempotency, outbox và kiểm lại provenance, không coi enqueue là đã hoàn tất.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/cab5fe91fc62afb4.png)

Hình 4.56. Dữ liệu và ranh giới lưu trữ

## 4.18. Trạng thái của Agent độc lập và nhóm

Sơ đồ trạng thái workflow P0–P3 ở phần trước không bao quát actor runtime. Agent độc lập có trạng thái chờ câu trả lời/phê duyệt và tiếp tục có điều kiện. Mỗi nhiệm vụ nhóm còn có attempt, lease và kết quả riêng; commit kết quả mới mở phụ thuộc. Chủ lượt xác nhận tiếp tục khi đủ điều kiện; không replay tác dụng phụ chưa rõ kết quả và không đồng nhất với auto-recovery của P3 non-edit.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/3bb2604303936daf.png)

Hình 4.57. Vòng đời Agent độc lập và nhóm

# CHƯƠNG 5. HIỆN THỰC VÀ GIAO DIỆN HỆ THỐNG

## 5.1. Công nghệ và tổ chức hệ thống

Backend sử dụng Python, FastAPI, SQLAlchemy bất đồng bộ và schema Pydantic. Frontend sử dụng React, TypeScript và Vite, với các thành phần quản lý trạng thái máy chủ và trạng thái tương tác theo phạm vi. Hạ tầng gồm PostgreSQL, pgvector, Redis, MinIO, Neo4j và các nhóm worker Celery. Các công nghệ được lựa chọn theo trách nhiệm lưu trữ, xử lý nền và truy hồi, không được xem là các tác tử nghiên cứu.

Bảng 5.1. Trách nhiệm của các lớp hiện thực

| Lớp | Công nghệ hoặc thành phần | Trách nhiệm |
|---|---|---|
| Giao diện | React, TypeScript, Vite | Tương tác, nguồn, hội thoại, trạng thái và trình xem kết quả |
| API | FastAPI, Pydantic | Xác thực, kiểm hình dạng yêu cầu, quyền và giao thức trả lời |
| Dịch vụ nghiệp vụ | Hội thoại, tác tử, học liệu, hồ sơ, Sổ tay | Điều phối điều kiện nghiệp vụ và giao dịch |
| Công cụ và mô hình | Registry, bộ chuyển đổi provider, OCR/ASR, embedding, rerank | Xử lý chuyên biệt trong phạm vi được phép |
| Lưu trữ quan hệ và vector | PostgreSQL, pgvector | Chủ thể, phiên bản, bằng chứng, trạng thái và vector |
| Chỉ mục bổ trợ | Neo4j, Redis | Quan hệ học liệu, cache và điều phối theo phạm vi |
| Đối tượng và tác vụ nền | MinIO, Celery, FFmpeg | Tệp, hàng đợi và xử lý sản phẩm dài |

Mô-đun nghiệp vụ phân biệt tiếp nhận yêu cầu, thực thi, công bố và xử lý sau giao dịch. Phần sinh nội dung không được tự thay ràng buộc dữ liệu. Tác tử đi qua lớp công cụ có hợp đồng; hệ thống không thực thi mã tùy ý do mô hình viết để tạo tệp hoặc truy cập máy chủ.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/660ef7d3b8796ae6.png)

Hình 5.1. Xác thực, quản lý phiên và quyền tài nguyên

## 5.2. Triển khai và môi trường thực thi

Docker Compose kết nối frontend, backend, worker và các dịch vụ lưu trữ trong mạng nội bộ. Các hàng đợi tách biệt giảm ảnh hưởng của OCR/ASR đến Study và phục hồi tác vụ. Mô hình cục bộ được lưu đệm để hạn chế tải lại khi worker khởi động. FFmpeg được cung cấp trong container xử lý media để mã hóa, ghép và kiểm tra tệp âm thanh, video.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/84425842a7809be9.png)

Hình 5.2. Sơ đồ triển khai theo các dịch vụ Docker Compose

Trong môi trường phát triển, mã nguồn được liên kết vào container để hỗ trợ cập nhật. Môi trường bàn giao sử dụng ảnh container theo phiên bản, kết hợp định danh mã nguồn và cấu hình kiểm thử. Khóa bí mật được tách khỏi nội dung công bố. Đánh giá tải, phục hồi và an toàn thư viện tiếp tục được thực hiện trước khi mở rộng triển khai công khai.

### 5.2.1. Quản lý dữ liệu, sao lưu và phục hồi

PostgreSQL quản lý trạng thái nghiệp vụ và tham chiếu tài nguyên; MinIO giữ tệp và tài sản; Neo4j cung cấp chỉ mục đồ thị; Redis broker duy trì hàng đợi độc lập với cache. Phương án phục hồi cần giữ tính tương ứng giữa phiên bản dữ liệu quan hệ, đối tượng và chỉ mục được công bố. Migration được quản lý bằng Alembic; việc nâng cấp và quay lui được kiểm tra trên cơ sở dữ liệu thử.

Giai đoạn hoàn thiện bố trí kiểm tra khôi phục từ bản sao lưu bằng các thao tác đọc nguồn, truy hồi và mở sản phẩm học tập. Đánh giá gián đoạn phân biệt mất cache với mất broker, lỗi lưu trữ với lỗi mô hình, đồng thời theo dõi quyền giữ xử lý, tác vụ lặp và trạng thái sau phục hồi. Hiện chưa có số đo dài hạn đủ để kết luận mức sẵn sàng vận hành quy mô lớn.

### 5.2.2. Luồng dữ liệu và quyền riêng tư

Khi gọi mô hình ngoài, nội dung gửi đi phụ thuộc tác vụ: câu hỏi và lịch sử trong phạm vi, đoạn trích được chọn, ảnh phục vụ suy luận thị giác hoặc kịch bản phục vụ TTS. Thông tin xác thực được dùng tại lớp kết nối, tách khỏi nội dung sinh. Quan sát học tập, bộ nhớ và quyền truy cập mô hình được xử lý theo người dùng hiện hành, kể cả khi hội thoại thuộc workspace dùng chung.

Xóa một bản ghi nghiệp vụ cần đồng bộ tài nguyên liên quan và cache theo chính sách vòng đời. Các URL ký trước có thời hạn sử dụng riêng. Cơ chế xuất toàn bộ dữ liệu cá nhân, thiết lập retention tập trung và nghiên cứu với người học là những hạng mục tiếp tục được xác định trong giai đoạn hoàn thiện; phạm vi hiện tại không đồng nhất với một hệ thống quản trị dữ liệu cá nhân đầy đủ.

## 5.3. Hiện thực kho học liệu và nguồn đa phương thức

Kho học liệu cung cấp nhập tệp, danh mục, trạng thái xử lý và xem nguồn. Các trạng thái tiếp nhận, lập chỉ mục và làm giàu được phân biệt để người dùng biết tài liệu đã sẵn sàng ở kênh nào. Tải lên thành công không đồng nghĩa ảnh, bảng và chỉ mục ngữ nghĩa đều đã có thể truy hồi.

Đường tải trực tiếp hoặc qua URL ký trước kiểm thông tin tệp trước khi đưa vào hàng đợi. Tiền xử lý chuẩn hóa nội dung, giữ phiên bản cùng vị trí và công bố chỉ mục theo trạng thái. Bảng tính được trình bày theo hàng/cột; ảnh và trang có định vị để người dùng kiểm lại nhận định thay vì chỉ xem một chuỗi văn bản đã mất cấu trúc.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/d0d3a4315e8bda46.png)

Hình 5.3. Trình tự tiếp nhận và các nhánh lập chỉ mục học liệu

![Sơ đồ hoặc giao diện minh họa](assets/report_media/64e4d34007fc351e.png)

Hình 5.4. Trạng thái tài liệu trong tiếp nhận và lập chỉ mục

![Sơ đồ hoặc giao diện minh họa](assets/report_media/11de41ebc41fa5c5.png)

Hình 5.5. Kho học liệu đa định dạng của bài toán thư viện mini

Workspace minh họa có đặc tả, dữ liệu bảng, chính sách và hai ảnh dùng cho đọc thị giác. Tên, loại, trạng thái và nguồn của tài liệu được hiển thị để hỗ trợ lựa chọn đúng phạm vi. Việc quản lý tệp tạo ra trong hội thoại được phân biệt với kho học liệu đầu vào.

## 5.4. Hiện thực Chat, Agent và nhóm Agent

Giao diện Chat thống nhất vùng trao đổi, lựa chọn nguồn, mô hình và các bảng thông tin phụ. Người dùng đọc câu trả lời và mở trích dẫn để xem tài liệu gốc hoặc đoạn liên quan. Danh sách nguồn được liên kết với bằng chứng thực dùng trong đáp án; các con số mức liên quan phục vụ quan sát truy hồi, không được diễn giải thành xác suất mọi nhận định đều đúng.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/d383895d14f1cd22.png)

Hình 5.6. Chat với câu trả lời và trích dẫn đã lưu

Agent riêng dùng cùng trải nghiệm trao đổi nhưng có cấu hình, kỹ năng và bộ nhớ riêng. Danh mục Agent cho phép mở hội thoại hoặc cấu hình; cấu hình được mở trong cùng ngữ cảnh để giảm việc chuyển sang trang không liên quan. Tệp đã tạo nằm trong phạm vi Agent, bên cạnh các học liệu gắn với tác tử; nguồn của tệp được giữ để người dùng phân biệt với tài liệu đã tải lên.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/7cf11d51e517d869.png)

Hình 5.7. Hội thoại với Agent có vai trò phân tích dữ liệu

Nhóm Agent cung cấp hồ sơ nhóm và tab Nhiệm vụ. Câu trao đổi hiển thị tên thành viên và người được nhắc, còn chi tiết phân công được xem tại bảng nhiệm vụ. Cách tổ chức này tách hội thoại tự nhiên khỏi thông tin điều phối mà vẫn cho phép truy theo một yêu cầu đến từng kết quả thành viên.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/6c01bfb612c88477.png)

Hình 5.8. Hội thoại nhóm và thông tin phân công nhiệm vụ

Các hình giao diện sử dụng workspace minh họa thiết kế thư viện mini với đặc tả, dữ liệu bảng và sơ đồ. Đây là dữ liệu tổng hợp phục vụ đánh giá và trình diễn, không phải dữ liệu vận hành của một thư viện đã triển khai. Ảnh chụp thể hiện chức năng và kết quả tại thời điểm ghi nhận, không thay bảng đánh giá chất lượng trong Chương 6.

## 5.5. Hiện thực Study và vòng lặp luyện tập

Xưởng học tập khai báo 16 loại sản phẩm, sử dụng vòng đời tác vụ lưu bền với hợp đồng đầu ra riêng. Quiz và flashcard có cấu trúc tương tác, còn các sản phẩm phân tích hoặc tóm tắt giữ nội dung, nguồn và thông tin phục vụ xem hoặc xuất. Chức năng so sánh nguồn đòi hỏi ít nhất hai tài liệu phân biệt có quyền đọc; không biến một tài liệu thành hai nguồn chỉ để thỏa điều kiện.

Bảng 5.2. Các nhóm sản phẩm và yêu cầu kiểm tra

| Nhóm | Đầu ra | Điều kiện chính |
|---|---|---|
| Quiz và flashcard | Câu hỏi, đáp án hoặc mặt thẻ, giải thích và nguồn | Đủ cấu trúc; phân biệt chấm máy chủ với tự đánh giá |
| Tóm tắt và hệ thống hóa | Nội dung rút gọn, dàn ý, khái niệm hoặc bản đồ | Giữ ý nghĩa và phạm vi nguồn |
| Phân tích và đối chiếu | Bảng so sánh, trường hợp, lộ trình hoặc nội dung có cấu trúc | Điều kiện nguồn và kiểu sản phẩm tương ứng |
| Audio và video | Kịch bản, âm thanh hoặc tệp hình–tiếng | Tệp thực, nội dung, thời lượng và đồng bộ phù hợp |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/f291f8aeee044301.png)

Hình 5.9. Quy trình tạo sản phẩm học tập và công bố kết quả

![Sơ đồ hoặc giao diện minh họa](assets/report_media/3dd7404e9e4a6d3f.png)

Hình 5.10. Vòng đời tác vụ sinh học liệu

### 5.5.1. Chấm điểm và quan sát học tập

Client gửi các đáp án theo thứ tự; máy chủ đọc bộ câu hỏi cùng đáp án đã lưu để chấm. Khóa chống lặp bảo vệ việc nộp lại do mạng: cùng một bài làm không tạo hai quan sát, còn lượt làm mới có định danh mới. Yêu cầu thiếu đáp án hoặc chỉ số không hợp lệ bị từ chối theo hợp đồng thay vì lấy điểm do client tự khai báo.

Kết quả được liên kết với người học, chủ đề, tài liệu và bài làm. Flashcard giữ tín hiệu tự đánh giá, không được xem có cùng độ tin cậy với bài chấm máy chủ. Tương tác được trợ lý hỗ trợ không tự trở thành quan sát độc lập. Sự phân loại này được duy trì khi tổng hợp hồ sơ và lựa chọn bước học tiếp.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/87a42165e0c40d71.png)

Hình 5.11. Luyện tập, chấm điểm và ghi nhận quan sát

![Sơ đồ hoặc giao diện minh họa](assets/report_media/1f42b38c8428559a.png)

Hình 5.12. Không gian học tập và các nội dung tự luyện

### 5.5.2. Sinh media và xuất tệp

Sinh video kết hợp kịch bản, kế hoạch cảnh, ảnh, chữ hoặc công thức, tổng hợp giọng nói và ghép tệp. Kế hoạch cảnh được kiểm về số lượng, nội dung và độ bao phủ trước khi tạo tài nguyên. Ảnh hợp lệ và cảnh hợp lệ được giữ; việc xử lý lại được giới hạn theo chính sách của tác vụ. Bản xem trước và bản xuất sử dụng cùng tài nguyên đã ghép để giảm khác biệt hình thức.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/d93490ae7edeaa34.png)

Hình 5.13. Tách kiểm ảnh, lời dẫn và tệp media đầu ra

Kịch bản hợp lệ không có nghĩa đã tạo đủ ảnh hoặc đã có MP4 đọc được. Hệ thống phân biệt trạng thái các giai đoạn và chỉ gắn tệp khi có sản phẩm thực. Độ đúng, khả năng giải mã và chất lượng giảng giải là các tiêu chí khác nhau; kết quả trong Chương 6 được giới hạn theo sản phẩm đã đo.

## 5.6. Bộ nhớ, cá nhân hóa và Trợ lý Sổ tay

Bộ nhớ được tách theo người dùng, Agent và nhóm. Nội dung ứng viên cần xác nhận được hiển thị riêng với nội dung được phép khai thác. Lịch sử phiên bản và thao tác khôi phục hỗ trợ người dùng kiểm soát thay đổi; hệ thống không tự suy ra rằng một dữ kiện ghi nhớ là kết quả đo năng lực học tập.

Quyết định học tập có cấu trúc gồm hành động, chủ đề, thời lượng, lý do và các phương án liên quan. Khi có hành động cần đồng ý, người dùng xem nội dung trước khi chấp thuận hoặc từ chối. Dữ liệu lịch sử được nạp lại từ máy chủ để tránh thể hiện hành động đang chờ như đã thực hiện thành công.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/f4645b4152aa7015.png)

Hình 5.14. Đề xuất chẩn đoán khi hồ sơ chưa có đủ quan sát

Sổ tay cung cấp trình biên tập trang cùng trợ lý bên cạnh. Người dùng chọn đoạn cần hỏi, chọn nguồn phù hợp và trao đổi trong luồng của trang. Các thao tác dưới câu trả lời gồm chèn, sao chép và xuất. Khi trang đổi, thao tác chèn cần xác nhận thay vì âm thầm thay nội dung mới bằng một kết quả được tạo từ bản cũ.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/143372a4621c2a80.png)

Hình 5.15. Trang Sổ tay và lịch sử trao đổi theo trang

Hành trình học trình bày lộ trình và tiến độ đã được lưu khi có dữ liệu, không tự tạo lộ trình hoặc kết quả học giả để lấp trạng thái rỗng. Sản phẩm không mở một bảng nghiên cứu nội bộ riêng như bước bắt buộc; việc đọc và tổng hợp học liệu được thực hiện trong Chat, Agent, nhóm hoặc Trợ lý Sổ tay.

## 5.7. Cấu hình mô hình và quan sát hoạt động

Cấu hình AI quản lý nguồn mô hình, tài khoản kết nối và khóa theo quyền của người dùng. Danh mục mô hình, khả năng được tài khoản cung cấp và trạng thái đã xác minh lời gọi là các thông tin khác nhau. Có tên mô hình trong danh mục không bảo đảm tài khoản còn hạn mức hoặc một yêu cầu thị giác cụ thể sẽ thành công.

Bộ lựa chọn giữ ranh giới giữa chọn thủ công và tự động. Thực nghiệm dùng mô hình cố định để tránh lẫn tác động của kiến trúc với tác động của mô hình. Những chuyển đổi dự phòng được phép ở một số sản phẩm nền cần lưu thông tin mô hình thực tế; chúng không tạo quyền tự thay mô hình trong phép đối sánh đã khóa.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/ca32aa77f50de6b8.png)

Hình 5.16. Quản lý danh mục mô hình và trạng thái kết nối

Hoạt động hệ thống được quan sát qua lượt thực thi, bước, thời gian, token, lỗi và trạng thái tác vụ. Thống kê giúp phát hiện độ trễ hoặc lỗi provider, không đo trực tiếp tính đúng của câu trả lời. Nội dung riêng tư được tách khỏi dữ liệu vận hành công bố; chức năng quản trị tiếp tục kiểm vai trò của người sử dụng.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/b308a099a6dc81ac.png)

Hình 5.17. Theo dõi hoạt động, thống kê và thông báo

### 5.7.1. Điều hướng và trạng thái tương tác

Các vùng nghiệp vụ gồm học liệu, Chat, danh mục Agent, học tập, Sổ tay, bộ nhớ và cấu hình. Ngăn phụ mở theo nhu cầu để giữ diện tích đọc trên màn hình hẹp. Trạng thái tải, rỗng, lỗi, chờ duyệt và kết quả đã lưu được phân biệt theo đối tượng đang mở. Phản hồi đến muộn của một lựa chọn cũ không được thay dữ liệu của workspace hoặc hội thoại hiện tại.

## 5.8. Kịch bản sử dụng tích hợp

Một kịch bản trung tâm bắt đầu bằng chọn học liệu, hỏi quy tắc hoặc đối chiếu sơ đồ, sau đó yêu cầu Agent phân tích sâu và nhóm thực hiện các phần việc có phụ thuộc. Người dùng mở nguồn để kiểm dữ kiện, xem tab Nhiệm vụ để theo phân công và ghi lại kết luận trong Sổ tay. Khi cần luyện tập, người dùng tạo sản phẩm học tập và nhận đề xuất phù hợp dữ liệu hồ sơ hiện có.

Bảng 5.3. Liên hệ chức năng với mục tiêu sử dụng

| Bước | Tác nhân hoặc thành phần | Kết quả cần quan sát |
|---|---|---|
| Đọc học liệu | Chat và truy hồi đa phương thức | Dữ kiện, nguồn và phần chưa xác định |
| Phân tích chuyên biệt | Agent có vai trò và kỹ năng | Kết quả đúng phạm vi, không tự cấp công cụ |
| Chia việc nhiều bước | Trưởng nhóm, thành viên và bộ lập lịch | Công việc, phụ thuộc, kết quả và bản tổng hợp |
| Biên soạn ghi chú | Trợ lý Sổ tay | Ngữ cảnh theo trang và thao tác chèn do người dùng chọn |
| Luyện tập và tư vấn | Study, hồ sơ và quyết định học tập | Bài làm có nguồn và đề xuất không vượt dữ liệu năng lực |

Kịch bản mô tả mục tiêu nghiệp vụ và cách quan sát, không xác nhận mọi lượt thực hiện đều đạt. Kết quả mô hình thật được đánh giá riêng trong Mục 6.11. Các quan sát chưa có hoặc bài làm chưa được thực hiện không được thêm vào hồ sơ chỉ để minh họa tiến độ học.

## 5.9. Giao diện lập trình theo nhóm chức năng

Hệ thống công bố 328 thao tác HTTP trên 271 đường dẫn. Các thao tác được tổ chức theo tài nguyên và tiếp tục kiểm quyền tại tầng dịch vụ. Danh mục gồm cả các API tương thích còn lưu để bảo toàn dữ liệu; sự tồn tại của endpoint không đồng nghĩa chức năng đó còn được mở trên giao diện.

Yêu cầu ghi cần xác thực, đối tượng đúng phạm vi và phiên bản hợp lệ khi hợp đồng yêu cầu. Lỗi quyền, xung đột hoặc hạn mức không được biến thành nội dung AI đã trả lời. Với truyền theo luồng, HTTP 200 chỉ xác nhận kết nối; kết quả thực cần đọc sự kiện kết thúc và bản ghi đã lưu.

### 5.9.1. Điểm truy cập dịch vụ

Bảng 5.4. API điểm truy cập dịch vụ

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/rag/ingest | Compatibility: khai báo nhập RAG nhưng handler còn placeholder |
| POST | /api/rag/query | Compatibility: gọi AI trực tiếp với contexts rỗng |
| GET | /api/rag/status | Compatibility: kiểm tra cấu hình dịch vụ RAG |
| GET | /api/health | Kiểm tra tiến trình tại /api/health |

### 5.9.2. Quản trị và giám sát hệ thống

Bảng 5.5. API quản trị và giám sát hệ thống

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/admin/ai-execution/summary | Tổng hợp tình trạng thực thi AI theo quyền quản trị |
| GET | /api/v1/admin/ai-execution/spans | Liệt kê hoạt động thực thi và bộ lọc thời gian |
| GET | /api/v1/admin/ai-execution/traces/{trace_id} | Đọc dấu vết của một lượt thực thi |
| POST | /api/v1/admin/ai-execution/alerts/{alert_key}/ack | Xác nhận đã tiếp nhận cảnh báo vận hành |
| GET | /api/v1/admin/ai-execution/metrics | Đọc chỉ số thực thi AI |
| GET | /api/v1/admin/users | Liệt kê và lọc người dùng quản trị |
| POST | /api/v1/admin/users | Tạo người dùng bằng quyền quản trị |
| GET | /api/v1/admin/users/{user_id}/avatar | Đọc ảnh đại diện người dùng |
| POST | /api/v1/admin/users/{user_id}/avatar | Cập nhật ảnh đại diện người dùng |
| DELETE | /api/v1/admin/users/{user_id}/avatar | Xóa ảnh đại diện người dùng |
| PATCH | /api/v1/admin/users/{user_id} | Cập nhật thông tin và trạng thái người dùng |
| PATCH | /api/v1/admin/users/{user_id}/role | Thay đổi vai trò hệ thống của người dùng |
| POST | /api/v1/admin/users/{user_id}/reset-password | Đặt lại mật khẩu người dùng |
| POST | /api/v1/admin/users/{user_id}/revoke-sessions | Thu hồi các phiên đăng nhập của người dùng |
| GET | /api/v1/admin/users/{user_id}/workspaces | Liệt kê workspace của người dùng |
| POST | /api/v1/admin/users/{user_id}/workspaces | Tạo workspace cho người dùng |
| PATCH | /api/v1/admin/workspaces/{workspace_id} | Quản trị thông tin workspace |
| DELETE | /api/v1/admin/workspaces/{workspace_id} | Quản trị xóa workspace |
| PATCH | /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership | Cập nhật quyền thành viên workspace |
| DELETE | /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership | Loại thành viên khỏi workspace |
| POST | /api/v1/admin/workspaces/{workspace_id}/transfer-owner | Chuyển chủ sở hữu workspace |

### 5.9.3. Lượt thực thi và nhiệm vụ

Bảng 5.6. API lượt thực thi và nhiệm vụ

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/agent-runs | Liệt kê lượt thực thi của hội thoại |
| POST | /api/v1/agent-runs/{run_id}/stop | Yêu cầu dừng lượt thực thi đúng chủ thể |
| GET | /api/v1/agent-runs/{run_id}/contract | Đọc trạng thái công khai thống nhất của lượt chạy |
| GET | /api/v1/agent-runs/{run_id}/tasks | Đọc nhiệm vụ và lần thực hiện của nhóm |
| GET | /api/v1/agent-runs/{run_id}/wait/{wait_id} | Đọc yêu cầu làm rõ hoặc hành động đang chờ |
| POST | /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply | Trả lời yêu cầu làm rõ đúng phiên bản |
| POST | /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision | Chấp thuận hoặc từ chối hành động tác tử đang chờ |
| GET | /api/v1/agent-runs/{run_id} | Xem trạng thái và kết quả Agent Run của người gọi |
| GET | /api/v1/agent-runs/{run_id}/steps | Xem các bước thực thi của Agent Run |
| GET | /api/v1/agent-runs/{run_id}/events | Đọc sự kiện của Agent Run theo thứ tự |
| GET | /api/v1/agent-runs/{run_id}/decisions | Xem quyết định của Agent Run |
| GET | /api/v1/agent-runs/{run_id}/recommendations | Xem đề xuất học tập của Agent Run |
| GET | /api/v1/agent-runs/{run_id}/approvals | Xem yêu cầu phê duyệt của Agent Run |
| POST | /api/v1/agent-runs/{run_id}/approvals/{approval_id} | Chấp thuận hoặc từ chối hành động Agent đề xuất |

### 5.9.4. Agent, nhóm và cấu hình

Bảng 5.7. API agent, nhóm và cấu hình

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/recall | Gợi nhớ theo phạm vi Agent hoặc nhóm |
| GET | /api/v1/agents/memory/{scope_kind}/{scope_id} | Liệt kê ký ức trong phạm vi có quyền |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id} | Tạo nội dung bộ nhớ theo điều kiện xác nhận |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/review | Duyệt hoặc từ chối nội dung bộ nhớ |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/merge | Hợp nhất nội dung bộ nhớ theo phiên bản |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/restore | Khôi phục phiên bản bộ nhớ |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge | Hoàn tác một thao tác hợp nhất bộ nhớ |
| GET | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/history | Đọc lịch sử thay đổi của nội dung bộ nhớ |
| PUT | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id} | Cập nhật nội dung bộ nhớ theo quyền |
| GET | /api/v1/agents/groups | Liệt kê nhóm Agent |
| POST | /api/v1/agents/groups | Tạo nhóm Agent và hội thoại liên quan |
| GET | /api/v1/agents/skills | Liệt kê kỹ năng có thể gắn cho Agent |
| POST | /api/v1/agents/skills | Đăng ký gói hướng dẫn kỹ năng |
| GET | /api/v1/agents/skills/{skill_id} | Đọc nội dung và thông tin kỹ năng |
| PUT | /api/v1/agents/skills/{skill_id} | Cập nhật kỹ năng |
| DELETE | /api/v1/agents/skills/{skill_id} | Xóa kỹ năng theo quyền |
| GET | /api/v1/agents/conversations/{conversation_id}/group | Đọc cấu hình nhóm của hội thoại |
| PUT | /api/v1/agents/conversations/{conversation_id}/group | Lưu cấu hình và thành viên nhóm |
| GET | /api/v1/agents/conversations/{conversation_id}/files | Liệt kê tệp thuộc Agent hoặc nhóm trong hội thoại |
| POST | /api/v1/agents/conversations/{conversation_id}/whiteboard | Ghim nội dung công khai vào ngữ cảnh nhóm |
| DELETE | /api/v1/agents/conversations/{conversation_id}/whiteboard/{entry_id} | Bỏ ghim nội dung công khai của nhóm |
| GET | /api/v1/agents/catalog | Đọc danh mục Agent và mẫu khởi tạo |
| GET | /api/v1/agents | Liệt kê Agent có quyền sử dụng |
| POST | /api/v1/agents | Tạo Agent với cấu hình và quyền ban đầu |
| GET | /api/v1/agents/conversations/{conversation_id}/members | Đọc các Agent tham gia hội thoại |
| POST | /api/v1/agents/conversations/{conversation_id}/members | Thêm Agent hợp lệ vào hội thoại |
| PUT | /api/v1/agents/conversations/{conversation_id}/members/{agent_id} | Cập nhật vai trò hoặc cấu hình tham gia |
| GET | /api/v1/agents/{agent_id}/revisions | Đọc lịch sử phiên bản cấu hình Agent |
| POST | /api/v1/agents/{agent_id}/conversations | Tạo hoặc mở hội thoại của Agent |
| GET | /api/v1/agents/{agent_id}/conversations | Liệt kê hội thoại đã lưu của Agent |
| GET | /api/v1/agents/{agent_id} | Đọc cấu hình Agent |
| PUT | /api/v1/agents/{agent_id} | Lưu phiên bản cấu hình Agent |
| DELETE | /api/v1/agents/{agent_id} | Xóa Agent theo quyền và chính sách vòng đời |
| POST | /api/v1/agents/{agent_id}/clone | Nhân bản cấu hình Agent trong phạm vi được phép |

### 5.9.5. Thống kê sử dụng

Bảng 5.8. API thống kê sử dụng

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/analytics/usage | Tổng hợp lượt gọi AI và token sử dụng |
| GET | /api/v1/analytics/usage/by-provider | Thống kê sử dụng theo nguồn AI |
| GET | /api/v1/analytics/usage/by-model | Thống kê sử dụng theo model |
| GET | /api/v1/analytics/usage/daily | Thống kê sử dụng AI theo ngày |
| GET | /api/v1/analytics/dashboard | Tổng hợp số liệu dashboard |
| GET | /api/v1/analytics/activity | Xem hoạt động gần đây |
| GET | /api/v1/analytics/costs | Phân tích chi phí theo dữ liệu sử dụng |

### 5.9.6. Khóa truy cập mô hình

Bảng 5.9. API khóa truy cập mô hình

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/apikeys | Xem trạng thái cấu hình API key đã che bí mật |
| POST | /api/v1/apikeys | Lưu hoặc thay thế API key của nguồn AI |
| DELETE | /api/v1/apikeys/{provider} | Xóa API key đã cấu hình |
| POST | /api/v1/apikeys/{provider}/test | Kiểm tra API key theo cơ chế từng provider |

### 5.9.7. Xác thực và phiên

Bảng 5.10. API xác thực và phiên

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/auth/google/login | Bắt đầu đăng nhập ứng dụng bằng Google |
| GET | /api/v1/auth/google/callback | Nhận callback đăng nhập Google |
| POST | /api/v1/auth/google/exchange | Đổi mã đăng nhập Google dùng một lần lấy phiên ứng dụng |
| POST | /api/v1/auth/register | Đăng ký tài khoản ứng dụng |
| POST | /api/v1/auth/login | Đăng nhập bằng email và mật khẩu |
| POST | /api/v1/auth/refresh | Làm mới phiên bằng refresh token |
| POST | /api/v1/auth/logout | Đăng xuất và thu hồi phiên |
| POST | /api/v1/auth/otp/request | Yêu cầu mã OTP theo mục đích |
| POST | /api/v1/auth/otp/verify | Xác minh mã OTP |
| POST | /api/v1/auth/forgot-password | Khôi phục mật khẩu bằng xác minh OTP |
| POST | /api/v1/auth/change-password | Thay đổi mật khẩu tài khoản |
| GET | /api/v1/auth/me | Đọc hồ sơ người dùng đang đăng nhập |
| GET | /api/v1/auth/recent-activity | Xem hoạt động tài khoản gần đây |

### 5.9.8. Danh mục học liệu

Bảng 5.11. API danh mục học liệu

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/categories/{workspace_id} | Liệt kê danh mục học liệu trong workspace |
| POST | /api/v1/categories/{workspace_id} | Tạo danh mục học liệu |
| PUT | /api/v1/categories/{category_id} | Cập nhật danh mục học liệu |
| DELETE | /api/v1/categories/{category_id} | Xóa danh mục học liệu |
| POST | /api/v1/categories/{category_id}/refresh-summary | Yêu cầu làm mới bản tóm tắt danh mục |
| POST | /api/v1/categories/documents/{document_id}/categorize | Phân loại tài liệu bằng cơ chế AI |
| PUT | /api/v1/categories/documents/{document_id}/category | Gán hoặc thay đổi danh mục của tài liệu |

### 5.9.9. Hội thoại và truyền theo luồng

Bảng 5.12. API hội thoại và truyền theo luồng

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/chat/capabilities | Đọc năng lực của các bề mặt tương tác |
| POST | /api/v1/chat/workspaces/{workspace_id}/conversations | Tạo hội thoại trong workspace |
| GET | /api/v1/chat/workspaces/{workspace_id}/conversations | Liệt kê hội thoại có phân trang và bộ lọc |
| GET | /api/v1/chat/conversations/{conversation_id} | Đọc chi tiết hội thoại |
| PUT | /api/v1/chat/conversations/{conversation_id} | Cập nhật thuộc tính hội thoại |
| DELETE | /api/v1/chat/conversations/{conversation_id} | Xóa hội thoại |
| POST | /api/v1/chat/conversations/bulk-delete | Xóa nhiều hội thoại trong một yêu cầu |
| PUT | /api/v1/chat/conversations/{conversation_id}/pin | Ghim hoặc bỏ ghim hội thoại |
| PUT | /api/v1/chat/conversations/{conversation_id}/archive | Lưu trữ hoặc khôi phục hội thoại |
| PUT | /api/v1/chat/conversations/{conversation_id}/note | Cập nhật ghi chú hội thoại |
| GET | /api/v1/chat/conversations/{conversation_id}/messages | Đọc lịch sử tin nhắn hội thoại |
| POST | /api/v1/chat/conversations/{conversation_id}/messages | Gửi tin nhắn theo giao diện phản hồi không streaming |
| GET | /api/v1/chat/messages/{message_id}/citations | Đọc nguồn trích dẫn của tin nhắn |
| PUT | /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit | Sửa tin nhắn người dùng và xử lý lại bằng SSE |
| POST | /api/v1/chat/stream | Gửi câu hỏi và nhận sự kiện Chat bằng SSE |
| GET | /api/v1/chat/workspace/{workspace_id}/images | Liệt kê ảnh trong các hội thoại của workspace |
| GET | /api/v1/chat/conversations/{conversation_id}/stats | Thống kê hội thoại trong workspace |
| GET | /api/v1/chat/workspaces/{workspace_id}/search-messages | Tìm kiếm tin nhắn trong workspace |
| GET | /api/v1/chat/research/capabilities | Đọc khả năng nghiên cứu của API tương thích |
| POST | /api/v1/chat/research | API tổng hợp có giới hạn theo nguồn được phép |
| DELETE | /api/v1/chat/research/{research_id} | Thu hồi kết quả nghiên cứu theo quyền |

### 5.9.10. Tài khoản mô hình CloudCode

Bảng 5.13. API tài khoản mô hình cloudcode

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/cloudcode/oauth/start | Khởi tạo liên kết CloudCode qua OAuth có phiên |
| GET | /api/v1/cloudcode/oauth/browser-callback | Nhận callback trình duyệt cho liên kết CloudCode |
| GET | /api/v1/cloudcode/oauth/status/{session_id} | Theo dõi trạng thái phiên liên kết CloudCode |
| POST | /api/v1/cloudcode/oauth/cancel | Hủy phiên liên kết CloudCode đang chờ |
| GET | /api/v1/cloudcode/oauth/url | Lấy URL OAuth cho quy trình liên kết CloudCode |
| POST | /api/v1/cloudcode/oauth/callback | Hoàn tất liên kết CloudCode bằng mã OAuth |
| POST | /api/v1/cloudcode/accounts/refresh-token | Nạp tài khoản CloudCode bằng refresh token |
| GET | /api/v1/cloudcode/accounts | Liệt kê tài khoản CloudCode trong phạm vi người gọi |
| POST | /api/v1/cloudcode/accounts | Thêm cấu hình tài khoản CloudCode |
| DELETE | /api/v1/cloudcode/accounts/{account_id} | Gỡ tài khoản hoặc liên kết CloudCode |
| POST | /api/v1/cloudcode/accounts/{account_id}/revoke-sharing | Thu hồi quyền chia sẻ tài khoản CloudCode |
| POST | /api/v1/cloudcode/accounts/{account_id}/default | Đặt tài khoản CloudCode mặc định |
| POST | /api/v1/cloudcode/accounts/{account_id}/refresh | Làm mới thông tin và quota của một tài khoản |
| GET | /api/v1/cloudcode/accounts/{account_id}/details | Đọc chi tiết tài khoản CloudCode được phép truy cập |
| POST | /api/v1/cloudcode/accounts/refresh-all | Làm mới thông tin các tài khoản CloudCode |
| GET | /api/v1/cloudcode/statistics | Thống kê tài khoản và quota CloudCode |
| POST | /api/v1/cloudcode/generate | Gọi sinh nội dung qua tài khoản CloudCode |
| GET | /api/v1/cloudcode/models | Liệt kê model CloudCode theo nguồn tài khoản |
| POST | /api/v1/cloudcode/reload | Nạp lại tài khoản CloudCode vào bộ quản lý |

### 5.9.11. Tổng quan hoạt động

Bảng 5.14. API tổng quan hoạt động

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/dashboard/patterns/{pattern_name} | Xem dashboard pattern RAG |
| GET | /api/v1/dashboard/system | Xem dashboard giám sát hệ thống |
| POST | /api/v1/dashboard/compare | So sánh chỉ số các pattern |
| GET | /api/v1/dashboard/patterns/{pattern_name}/export/json | Xuất dashboard pattern dạng JSON |
| GET | /api/v1/dashboard/patterns/{pattern_name}/export/html | Xuất dashboard pattern dạng HTML |
| GET | /api/v1/dashboard/system/export/json | Xuất dashboard hệ thống dạng JSON |
| GET | /api/v1/dashboard/system/export/html | Xuất dashboard hệ thống dạng HTML |
| GET | /api/v1/dashboard/health | Tóm tắt tình trạng monitoring |
| GET | /api/v1/dashboard/patterns | Liệt kê các pattern được dashboard theo dõi |

### 5.9.12. Học liệu và phiên bản

Bảng 5.15. API học liệu và phiên bản

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/documents/upload | Tải tệp học liệu và tạo yêu cầu xử lý |
| POST | /api/v1/documents/upload-url | Nhập học liệu từ URL được kiểm tra an toàn |
| GET | /api/v1/documents | Liệt kê học liệu theo workspace và bộ lọc |
| GET | /api/v1/documents/{document_id} | Đọc chi tiết học liệu |
| DELETE | /api/v1/documents/{document_id} | Xóa học liệu |
| PATCH | /api/v1/documents/{document_id}/title | Cập nhật tiêu đề học liệu theo quyền |
| POST | /api/v1/documents/{document_id}/presigned-confirm | Xác nhận tệp đã tải bằng presigned URL |
| POST | /api/v1/documents/{document_id}/archive | Lưu trữ học liệu |
| POST | /api/v1/documents/{document_id}/restore | Khôi phục học liệu đã lưu trữ |
| POST | /api/v1/documents/{document_id}/reindex | Yêu cầu lập chỉ mục lại học liệu |
| POST | /api/v1/documents/{document_id}/retry-enrichment | Thử lại làm giàu học liệu |
| GET | /api/v1/documents/{document_id}/versions | Liệt kê các phiên bản tài liệu |
| GET | /api/v1/documents/{document_id}/chunks | Xem các đoạn trích và metadata học liệu |
| GET | /api/v1/documents/{document_id}/text | Đọc nội dung học liệu đã trích xuất |
| GET | /api/v1/documents/{document_id}/download | Tải xuống tệp học liệu gốc |

### 5.9.13. Phản hồi chất lượng

Bảng 5.16. API phản hồi chất lượng

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/feedback/like | Gửi phản hồi hài lòng cho câu trả lời |
| POST | /api/v1/feedback/dislike | Gửi phản hồi chưa hài lòng cho câu trả lời |
| POST | /api/v1/feedback/report | Báo cáo vấn đề của câu trả lời |
| GET | /api/v1/feedback/summary | Đọc thống kê phản hồi hiện có trong bộ nhớ tiến trình |

### 5.9.14. Tình trạng dịch vụ

Bảng 5.17. API tình trạng dịch vụ

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/health | Kiểm tra sức khỏe API cơ bản |
| GET | /api/v1/health/detailed | Kiểm tra sức khỏe chi tiết các thành phần |
| GET | /api/v1/health/ready | Kiểm tra điều kiện sẵn sàng phục vụ |
| GET | /api/v1/health/live | Kiểm tra tiến trình còn hoạt động |
| GET | /api/v1/health/providers | Đọc tình trạng các provider AI |
| GET | /api/v1/health/monitor/{provider} | Đọc lịch sử kiểm tra provider |

### 5.9.15. Sinh và quản lý ảnh

Bảng 5.18. API sinh và quản lý ảnh

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/images/generate | Tạo ảnh theo prompt và model được chọn |
| GET | /api/v1/images/models | Liệt kê model hỗ trợ tạo ảnh |

### 5.9.16. Hồ sơ, quan sát và tư vấn học tập

Hành trình học trên giao diện hiện tại chỉ xem lộ trình và tiến độ đã lưu; API ghi được liệt kê để mô tả hợp đồng backend, không hàm ý có biểu mẫu thiết lập tương ứng.

Bảng 5.19. API hồ sơ, quan sát và tư vấn học tập

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/learning/planner/goals/{item_id} | Đọc mục tiêu học tập |
| PUT | /api/v1/learning/planner/goals/{item_id} | Cập nhật mục tiêu học tập |
| POST | /api/v1/learning/planner/goals | Tạo mục tiêu học tập |
| GET | /api/v1/learning/planner/tasks | Liệt kê công việc học tập |
| POST | /api/v1/learning/planner/tasks | Tạo công việc học tập |
| PUT | /api/v1/learning/planner/tasks/{item_id} | Cập nhật công việc học tập |
| DELETE | /api/v1/learning/planner/tasks/{item_id} | Xóa công việc học tập |
| POST | /api/v1/learning/planner/events | Tạo sự kiện lịch học |
| PUT | /api/v1/learning/planner/events/{item_id} | Cập nhật sự kiện lịch học |
| DELETE | /api/v1/learning/planner/events/{item_id} | Xóa sự kiện lịch học |
| GET | /api/v1/learning/planner/calendar | Đọc lịch học theo phạm vi thời gian |
| GET | /api/v1/learning/planner/export | Xuất lịch học |
| POST | /api/v1/learning/planner/reminders | Tạo lời nhắc theo điều kiện lịch học |
| GET | /api/v1/learning/journeys/{key} | Đọc nội dung theo khóa và phạm vi chủ sở hữu |
| POST | /api/v1/learning/journeys/{key}/outline | API tạo đề cương hành trình; UI hiện hành chỉ xem dữ liệu đã lưu |
| POST | /api/v1/learning/journeys/{key}/actions | Thực hiện thao tác có điều kiện trên tài nguyên |
| POST | /api/v1/learning/journeys/{key}/attempts | API nộp bài theo hợp đồng hành trình học |

### 5.9.17. Bộ nhớ cá nhân

Bảng 5.20. API bộ nhớ cá nhân

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/memori/pending-facts/{entity_id} | Liệt kê ứng viên bộ nhớ đang chờ duyệt |
| POST | /api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve | Phê duyệt ứng viên để trở thành bộ nhớ sử dụng được |
| DELETE | /api/v1/memori/pending-facts/{entity_id}/{candidate_id} | Từ chối ứng viên bộ nhớ |
| POST | /api/v1/memori/recall | Gợi nhớ dữ kiện trong phạm vi cá nhân và workspace |
| GET | /api/v1/memori/facts/{entity_id} | Liệt kê dữ kiện bộ nhớ đã lưu |
| POST | /api/v1/memori/facts/{entity_id} | Thêm dữ kiện bộ nhớ chủ động |
| POST | /api/v1/memori/facts/bulk-delete | Xóa nhiều dữ kiện bộ nhớ |
| POST | /api/v1/memori/triples/{entity_id} | Thêm quan hệ tri thức vào bộ nhớ |
| GET | /api/v1/memori/knowledge-graph/{entity_id} | Đọc đồ thị tri thức cá nhân trong workspace |
| GET | /api/v1/memori/stats/{entity_id} | Thống kê bộ nhớ |
| DELETE | /api/v1/memori/facts/{fact_id} | Xóa một dữ kiện bộ nhớ |
| PATCH | /api/v1/memori/facts/{fact_id}/content | Sửa nội dung dữ kiện bộ nhớ |
| DELETE | /api/v1/memori/cleanup/{entity_id} | Dọn dữ kiện theo điều kiện hỗ trợ |
| POST | /api/v1/memori/preferences/{entity_id} | Thêm tùy chọn cá nhân |
| GET | /api/v1/memori/preferences/{entity_id} | Đọc tùy chọn cá nhân |
| PUT | /api/v1/memori/preferences/{entity_id}/{pref_id} | Cập nhật tùy chọn cá nhân |
| DELETE | /api/v1/memori/preferences/{entity_id}/{pref_id} | Xóa tùy chọn cá nhân |
| POST | /api/v1/memori/attributes/{entity_id} | Thêm thuộc tính cá nhân |
| GET | /api/v1/memori/attributes/{entity_id} | Đọc thuộc tính cá nhân |
| PUT | /api/v1/memori/attributes/{entity_id}/{attr_id} | Cập nhật thuộc tính cá nhân |
| DELETE | /api/v1/memori/attributes/{entity_id}/{attr_id} | Xóa thuộc tính cá nhân |
| GET | /api/v1/memori/analytics/health/{entity_id} | Đọc chỉ số sức khỏe bộ nhớ |
| GET | /api/v1/memori/analytics/usage/{entity_id} | Phân tích mức sử dụng bộ nhớ |
| GET | /api/v1/memori/analytics/top-facts/{entity_id} | Liệt kê dữ kiện bộ nhớ được sử dụng nhiều |
| PATCH | /api/v1/memori/facts/{fact_id}/importance | Điều chỉnh độ quan trọng của dữ kiện |
| POST | /api/v1/memori/facts/{fact_id}/pin | Ghim hoặc bỏ ghim dữ kiện bộ nhớ |

### 5.9.18. Danh mục mô hình

Bảng 5.21. API danh mục mô hình

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/models | Liệt kê catalog model và trạng thái kết nối |
| GET | /api/v1/models/available | Liệt kê model hiện đủ điều kiện sử dụng |
| GET | /api/v1/models/by-provider/{provider} | Lọc model theo nguồn AI |
| GET | /api/v1/models/by-type/{model_type} | Lọc model theo nhóm tính năng |

### 5.9.19. Thông báo

Bảng 5.22. API thông báo

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/notifications/sync | Đồng bộ hộp thông báo của người dùng |
| POST | /api/v1/notifications/review-reminder | Kiểm tra lời nhắc ôn tập cho người dùng |
| GET | /api/v1/notifications/inbox | Đọc hộp thư thông báo của người dùng |
| POST | /api/v1/notifications | Tạo thông báo bằng quyền quản trị |
| PUT | /api/v1/notifications/{notification_id}/read | Đánh dấu một thông báo đã đọc |
| PUT | /api/v1/notifications/read-all | Đánh dấu toàn bộ thông báo của người dùng đã đọc |

### 5.9.20. Liên kết xác thực

Bảng 5.23. API liên kết xác thực

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/oauth/google/login | Legacy: mở đăng nhập Google cho CloudCode |
| GET | /api/v1/oauth/google/callback | Legacy: nhận callback và nạp CloudCode |
| GET | /api/v1/oauth/accounts | Legacy: trang HTML liệt kê tài khoản CloudCode |

### 5.9.21. Tùy chọn cá nhân

Bảng 5.24. API tùy chọn cá nhân

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/preferences | Đọc tùy chọn cá nhân |
| PUT | /api/v1/preferences | Cập nhật tùy chọn cá nhân |

### 5.9.22. Nhà cung cấp mô hình

Bảng 5.25. API nhà cung cấp mô hình

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/providers/stats | Thống kê các nguồn AI |
| GET | /api/v1/providers/accounts | Liệt kê tài khoản provider theo phạm vi truy cập |
| POST | /api/v1/providers/accounts/{provider}/{index}/enable | Bật tài khoản provider |
| POST | /api/v1/providers/accounts/{provider}/{index}/disable | Tắt tài khoản provider |
| GET | /api/v1/providers/cloudcode/accounts | Liệt kê tài khoản CloudCode qua giao diện provider |
| GET | /api/v1/providers/cloudcode/stats | Thống kê CloudCode qua giao diện provider |
| GET | /api/v1/providers/cloudcode/models | Đọc model CloudCode qua giao diện provider |

### 5.9.23. Truy hồi học liệu

Bảng 5.26. API truy hồi học liệu

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/search/index | Tìm kiếm hợp nhất trong phạm vi workspace |
| GET | /api/v1/search/timeline | Đọc dòng thời gian của kết quả tìm kiếm |
| POST | /api/v1/search/details | Đọc chi tiết đối tượng tìm kiếm được phép truy cập |

### 5.9.24. Sản phẩm học tập

Các đường dẫn internal-research và đề xuất chỉnh sửa Sổ tay thuộc lớp tương thích, không phải các bảng điều khiển còn mở trong sản phẩm.

Bảng 5.27. API sản phẩm học tập

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/study/runs | Tạo tác vụ chuyển đổi học liệu theo loại nội dung |
| GET | /api/v1/study/runs | Liệt kê tác vụ học tập |
| GET | /api/v1/study/runs/{run_id} | Đọc trạng thái và kết quả tác vụ học tập |
| DELETE | /api/v1/study/runs/{run_id} | Xóa tác vụ học tập |
| POST | /api/v1/study/runs/{run_id}/cancel | Hủy tác vụ học tập |
| POST | /api/v1/study/runs/{run_id}/retry | Thử lại tác vụ học tập |
| GET | /api/v1/study/quizzes | Liệt kê bộ câu hỏi |
| POST | /api/v1/study/quizzes | Tạo bộ câu hỏi thủ công |
| POST | /api/v1/study/ai-edit | Chỉnh sửa nội dung học tập bằng AI |
| GET | /api/v1/study/learner-profile | Đọc hồ sơ học tập có nguồn của người dùng |
| GET | /api/v1/study/artifacts | Liệt kê sản phẩm học tập |
| POST | /api/v1/study/artifacts | Lưu sản phẩm học tập thủ công |
| GET | /api/v1/study/artifact-summaries | Liệt kê thông tin tóm tắt sản phẩm học tập |
| POST | /api/v1/study/artifacts/generate | Sinh sản phẩm học tập theo giao diện artifact |
| GET | /api/v1/study/artifacts/{artifact_id} | Đọc nội dung sản phẩm học tập |
| DELETE | /api/v1/study/artifacts/{artifact_id} | Xóa sản phẩm học tập |
| POST | /api/v1/study/results/bulk-delete | Xóa nhiều kết quả học tập |
| GET | /api/v1/study/files | Liệt kê tệp được tạo trong phạm vi cho phép |
| POST | /api/v1/study/files | Tạo tài liệu theo hợp đồng đầu ra |
| GET | /api/v1/study/artifacts/{artifact_id}/download | Tải sản phẩm học tập |
| POST | /api/v1/study/artifacts/{artifact_id}/export | Chuẩn bị bản xuất sản phẩm học tập |
| GET | /api/v1/study/artifacts/{artifact_id}/export/status | Theo dõi trạng thái bản xuất |
| POST | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index} | Yêu cầu tạo hình minh họa cho sản phẩm học tập |
| GET | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index} | Đọc hình minh họa của sản phẩm học tập |
| POST | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index} | Yêu cầu tạo cảnh video học tập |
| GET | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index} | Đọc cảnh video học tập |
| PATCH | /api/v1/study/artifacts/{artifact_id}/progress | Cập nhật tiến độ học sản phẩm |
| POST | /api/v1/study/outputs/notebook | Lưu đầu ra học tập vào sổ tay |
| GET | /api/v1/study/quizzes/{quiz_id} | Đọc nội dung bộ câu hỏi |
| DELETE | /api/v1/study/quizzes/{quiz_id} | Xóa bộ câu hỏi |
| PATCH | /api/v1/study/quizzes/{quiz_id}/attempt | Nộp và chấm lượt làm quiz phía máy chủ |
| GET | /api/v1/study/flashcards | Liệt kê bộ thẻ ghi nhớ |
| POST | /api/v1/study/flashcards | Tạo bộ thẻ ghi nhớ thủ công |
| GET | /api/v1/study/flashcards/{deck_id} | Đọc bộ thẻ ghi nhớ |
| DELETE | /api/v1/study/flashcards/{deck_id} | Xóa bộ thẻ ghi nhớ |
| PATCH | /api/v1/study/flashcards/{deck_id}/cards/{card_id} | Cập nhật trạng thái ôn tập thẻ |
| PATCH | /api/v1/study/flashcards/{deck_id}/reset | Đặt lại tiến độ bộ thẻ |
| POST | /api/v1/study/notebook-assistant/{page_key}/promote | Chuyển ngữ cảnh bản nháp sang trang đã lưu |
| GET | /api/v1/study/notebook-assistant/{page_key}/anchors | Đọc neo đoạn nội dung của trang |
| PUT | /api/v1/study/notebook-assistant/{page_key}/anchors | Lưu neo đoạn sau kiểm phiên bản trang |
| GET | /api/v1/study/notebook-assistant/{page_key}/threads | Liệt kê luồng trao đổi thuộc trang Sổ tay |
| POST | /api/v1/study/notebook-assistant/{page_key}/threads | Tạo luồng trao đổi riêng của trang |
| GET | /api/v1/study/notebook-assistant/{page_key}/proposals | Đọc đề xuất cũ ở lớp tương thích; không mở bảng đề xuất trên UI |
| POST | /api/v1/study/notebook-assistant/{page_key}/proposals | API tạo đề xuất tương thích dữ liệu cũ |
| POST | /api/v1/study/notebook-assistant/{page_key}/proposals/{proposal_id}/resolve | API giải quyết đề xuất cũ theo phiên bản và quyền |
| GET | /api/v1/study/notebook-assistant/{page_key} | Đọc lịch sử trợ lý theo trang và luồng |
| DELETE | /api/v1/study/notebook-assistant/{page_key} | Xóa lịch sử trong phạm vi trang hoặc luồng được chọn |
| POST | /api/v1/study/notebook-assistant/{page_key}/stream | Gửi yêu cầu tới trợ lý Sổ tay theo luồng SSE |
| GET | /api/v1/study/internal-research | Liệt kê nội dung nghiên cứu đã lưu ở lớp tương thích |
| POST | /api/v1/study/internal-research | API tạo nội dung nghiên cứu tương thích |
| GET | /api/v1/study/internal-research/{key} | Đọc nội dung theo khóa và phạm vi chủ sở hữu |
| POST | /api/v1/study/internal-research/{key}/actions | Thực hiện thao tác có điều kiện trên tài nguyên |
| POST | /api/v1/study/internal-research/{key}/export | Xuất nội dung đã lưu theo quyền |

### 5.9.25. Công cụ đọc dữ liệu nội bộ

Bảng 5.28. API công cụ đọc dữ liệu nội bộ

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/tools/documents/count | Đếm học liệu được phép truy cập |
| GET | /api/v1/tools/documents/list | Liệt kê học liệu qua công cụ nội bộ |
| GET | /api/v1/tools/documents/stats | Thống kê học liệu qua công cụ nội bộ |
| GET | /api/v1/tools/documents/search | Tìm học liệu theo tên |
| GET | /api/v1/tools/documents/recent | Liệt kê học liệu mới tải lên |
| GET | /api/v1/tools/documents/largest | Liệt kê học liệu dung lượng lớn |
| GET | /api/v1/tools/documents/by-type | Lọc học liệu theo loại tệp |
| GET | /api/v1/tools/documents/by-date | Tìm học liệu theo khoảng ngày |
| GET | /api/v1/tools/analytics/chat-stats | Thống kê Chat qua công cụ nội bộ |
| GET | /api/v1/tools/analytics/most-cited | Liệt kê tài liệu được trích dẫn nhiều |
| GET | /api/v1/tools/workspace/storage | Thống kê dung lượng lưu trữ |

### 5.9.26. Nhập giọng nói

Bảng 5.29. API nhập giọng nói

| HTTP | URL | Chức năng |
|---|---|---|
| POST | /api/v1/voice/transcribe | Chuyển âm thanh người dùng thành văn bản |
| GET | /api/v1/voice/status | Kiểm tra khả năng chuyển giọng nói thành văn bản |

### 5.9.27. Workspace và thành viên

Bảng 5.30. API workspace và thành viên

| HTTP | URL | Chức năng |
|---|---|---|
| GET | /api/v1/workspaces | Liệt kê workspace người dùng được tham gia |
| POST | /api/v1/workspaces | Tạo workspace |
| GET | /api/v1/workspaces/{workspace_id} | Đọc thông tin workspace |
| PUT | /api/v1/workspaces/{workspace_id} | Cập nhật cấu hình workspace |
| DELETE | /api/v1/workspaces/{workspace_id} | Xóa workspace theo quyền sở hữu |
| GET | /api/v1/workspaces/{workspace_id}/overview | Đọc tổng quan workspace |
| POST | /api/v1/workspaces/{workspace_id}/leave | Rời workspace |
| POST | /api/v1/workspaces/{workspace_id}/members | Mời hoặc thêm thành viên workspace |
| GET | /api/v1/workspaces/{workspace_id}/members | Liệt kê thành viên workspace |
| DELETE | /api/v1/workspaces/{workspace_id}/members/{user_id} | Xóa thành viên workspace |
| PUT | /api/v1/workspaces/{workspace_id}/members/{user_id} | Thay đổi vai trò thành viên workspace |
| POST | /api/v1/workspaces/{workspace_id}/documents/presigned-upload | Cấp presigned URL tải học liệu |
| POST | /api/v1/workspaces/{workspace_id}/documents/upload | Tải học liệu qua đường dẫn workspace |
| GET | /api/v1/workspaces/{workspace_id}/documents | Liệt kê học liệu qua đường dẫn workspace |

## 5.10. Kiến trúc và hợp đồng API

Router xác thực phiên, kiểm dữ liệu Pydantic và giới hạn tần suất; tầng dịch vụ tiếp tục kiểm workspace, owner, nguồn và revision. Các thao tác ghi dùng khóa hoặc idempotency theo hợp đồng tài nguyên, không chỉ dựa vào việc token JWT hợp lệ.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/145a7c78c9a4b30b.png)

Hình 5.18. Kiến trúc và ranh giới API

Chat và Agent chia sẻ điểm vào hội thoại nhưng được dispatch theo snapshot capability; Sổ tay có page/thread riêng, Study dùng Job bền vững. Actor action như tạo task hay gửi thông điệp là hợp đồng nội bộ runtime, không được bịa thành endpoint REST. Với SSE, kết nối HTTP 200 không phải thành công nghiệp vụ: client đọc trạng thái terminal và đối chiếu SAVED/history. Ghi dữ liệu chuẩn trước khi dispatch tác vụ nền.

401/403 phản ánh xác thực hoặc quyền; 409 thường là xung đột writer/revision; 422 là dữ liệu sai; 429 là hạn mức. Mã lỗi cụ thể phụ thuộc endpoint. OpenAPI liệt kê schema khai báo, còn các điều kiện quyền và publication phải đọc cùng đặc tả dịch vụ. Các API proposal, research và ghi hành trình còn giữ tương thích không đồng nghĩa giao diện hiện tại có các chức năng đó.

# CHƯƠNG 6. THỰC NGHIỆM, KIỂM THỬ VÀ ĐÁNH GIÁ

## 6.1. Mục tiêu và câu hỏi đánh giá

Thực nghiệm đánh giá ba năng lực gắn với tên đề tài: phân tích học liệu đa phương thức, thực thi tác tử tự chủ và phối hợp nhóm, ra quyết định học tập cá nhân. Các phép đo được tổ chức theo thành phần và theo tình huống tích hợp. Không dùng số lượng tác tử hoặc số chức năng để thay thế bằng chứng về chất lượng đầu ra.

Bảng 6.1. Câu hỏi nghiên cứu và thiết kế đánh giá

| Câu hỏi | Nội dung cần quan sát | Dữ liệu và chỉ số |
|---|---|---|
| RQ1 | Truy hồi và trả lời từ văn bản, bảng, ảnh | MultiModalQA; Recall/Hit, EM/F1 |
| RQ2 | Vòng dùng công cụ và phối hợp chuyên gia | ReAct-style, MM-ReAct-style, Magentic-One-style; QA và tình huống tích hợp |
| RQ3 | Ảnh hưởng của kiểm chứng bằng chứng | P0/P1 và RAGTruth; EM/F1, precision/recall |
| RQ4 | Trạng thái người học và lựa chọn hành động | Cognitive Tutor example; AUC/Brier/log loss; tuân thủ ràng buộc |

Năm phương pháp nghiên cứu được lựa chọn gồm SAKT (2019) [12], RAG (2020) [1], ReAct (2023) [6], MM-ReAct (2023) [13] và Magentic-One (2024) [14]. Việc phân bổ này bao phủ mô hình trước năm 2020, ba phương pháp giai đoạn 2020-2024 và một phương pháp giai đoạn 2024-2025; năm 2024 chỉ được tính một lần trong nhóm được phân bổ. Các phương pháp không cùng nhiệm vụ được đối chiếu theo thành phần phù hợp, không xếp AUC của dự đoán học tập cạnh F1 của hỏi đáp để tạo một thứ hạng chung.

## 6.2. Dữ liệu và điều kiện thực nghiệm

Bảng 6.2. Dữ liệu sử dụng trong đánh giá

| Dữ liệu | Quy mô thực dùng | Mục đích và phạm vi |
|---|---|---|
| MultiModalQA [3] | 420 câu truy hồi; 140 câu QA; bảy nhóm | Tập development; nguồn ứng viên chính thức theo câu |
| RAGTruth [8] | 150 nguồn QA khác nhau; một phản hồi/nguồn | Phát hiện thông tin không được nguồn hỗ trợ ở mức phản hồi |
| Cognitive Tutor example [10] | 16.857 tương tác; 587 người; 12 kỹ năng | Dự đoán tương tác kế tiếp; không phải toàn bộ Cognitive Tutor |
| Tình huống quyết định | 32 tình huống; tám họ đặc tả | Dữ liệu phát triển nội bộ; đánh giá ràng buộc hành động |
| Workspace thư viện mini | Chính sách, bảng thiết kế, ảnh và yêu cầu nhiều vai | Quan sát Agent/Team trong sản phẩm; tách khỏi benchmark công khai |

### 6.2.1. Lấy mẫu và kiểm soát đầu vào

MultiModalQA gồm các nhóm text, table, image, image+text, image+table, table+text và table+table. Phép đo truy hồi lấy 60 câu mỗi nhóm, tổng 420 câu. Phép đo QA lấy 20 câu mỗi nhóm từ thứ tự ID đã khóa, tổng 140 câu. Nhóm table+table biểu diễn việc phối hợp nhiều bảng. Lấy mẫu dùng seed 20261127 và không chọn theo chất lượng đáp án dự đoán.

Nguồn ứng viên gồm 7.716 tài nguyên duy nhất: 4.094 văn bản, 3.266 ảnh và 356 bảng. Truy hồi được đánh giá trong tập ứng viên của từng câu, không phải tìm kiếm trên toàn bộ kho. Ảnh được đọc từ dữ liệu gốc; không chỉ sử dụng tên file hoặc chú thích rồi coi là đã đánh giá khả năng nhìn ảnh.

Bảy cấu hình QA dùng cùng 140 câu, cùng thứ tự top-5 nguồn và cùng model gemini-3.8-flash-low ở nhiệt độ 0. Tổng số cặp câu hỏi-cấu hình là 980. Nhãn đáp án và nhãn nguồn hỗ trợ chỉ dùng để chấm; không được cung cấp cho quy trình trả lời hoặc bước trích đáp án.

Bảng 6.3. Thiết lập của từng nhóm phép đo

| Phép đo | Thiết lập cố định | Đơn vị đánh giá |
|---|---|---|
| Truy hồi | Embedding văn bản multilingual-mpnet; ảnh CLIP ViT-B/32; top-1/top-5 | 420 câu và cụm dùng chung nguồn |
| QA có kiểm soát | 64.000 input; 6.000 output; 180 giây; tối đa 1.536 output/lệnh; gồm bước trích đáp án | 140 câu cho mỗi cấu hình |
| Critic | claude-sonnet-4-6; 30.000 input; 3.200 output; 180 giây | 150 phản hồi thuộc 150 nguồn |
| SAKT | Một seed; huấn luyện CPU; chọn checkpoint theo dev log loss | 3.334 tương tác test của 118 người |
| Team sản phẩm | 64.000 input; 10.000 output; 8 công cụ; 240 giây cho toàn lượt | Một yêu cầu gốc gồm ba task độc lập |

### 6.2.2. Chỉ số và đơn vị thống kê

Với câu hỏi q, G(q) là tập nguồn hỗ trợ và R(q,k) là k nguồn truy hồi đầu tiên. Recall@k = |G(q) ∩ R(q,k)| / |G(q)|; Hit@k bằng 1 nếu giao hai tập khác rỗng và bằng 0 trong trường hợp còn lại. Recall đo mức bao phủ nguồn, còn Hit đo khả năng tìm được ít nhất một nguồn phù hợp. Cả hai chưa đánh giá nội dung câu trả lời.

Đáp án QA được chấm bằng bộ đánh giá danh sách EM/F1 chính thức của MultiModalQA. EM yêu cầu khớp sau chuẩn hóa của bộ chấm; F1 phản ánh mức chồng lấp đáp án và ghi nhận đúng một phần. Độ phủ đáp án được báo cùng điểm để phân biệt khả năng cung cấp câu trả lời với độ khớp nội dung. Điểm vận hành luôn giữ mẫu số 140; trường hợp không có dự đoán đáp án được giữ trong mẫu số, không loại để tính riêng trên các đầu ra thuận lợi.

Ở bài toán kiểm chứng, nhãn dương là phản hồi chứa thông tin không được nguồn hỗ trợ. Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 là trung bình điều hòa. Với dự đoán học tập, AUC đo khả năng xếp hạng, Brier = trung bình (p-y)² và log loss = trung bình -[y ln(p)+(1-y)ln(1-p)]. AUC cao hơn là tốt hơn; Brier và log loss thấp hơn là tốt hơn.

So sánh ghép cặp dùng cùng câu hỏi. QA lấy lại mẫu theo 117 cụm nguồn, truy hồi theo 385 thành phần dùng chung nguồn, còn learner theo người học. Bootstrap dùng 10.000 lần lặp và seed 20261127. Khoảng tin cậy 95% là phân tích khám phá, chưa điều chỉnh đa kiểm định. Số lần chạy cấu hình không được đồng nhất với số mẫu độc lập.

## 6.3. Truy hồi đa phương thức và loại bỏ thành phần

Bảng 6.4. Truy hồi trên 420 câu MultiModalQA

| Cấu hình | Recall@1 | Hit@1 | Recall@5 | Hit@5 |
|---|---|---|---|---|
| BM25 | 40,11 | 54,76 | 68,63 | 84,05 |
| Dense văn bản | 43,61 | 56,67 | 68,63 | 85,71 |
| Hybrid văn bản | 43,29 | 57,38 | 71,13 | 86,67 |
| Hybrid văn bản có trọng số | 43,02 | 56,90 | 71,24 | 87,62 |
| Native hybrid ảnh/bảng | 50,91 | 65,71 | 65,82 | 83,81 |

Các số trong Bảng 6.4 tính theo phần trăm. Hybrid văn bản đạt Recall@5 71,13%, trong khi native hybrid ảnh/bảng đạt 65,82%. Sự hiện diện của kênh ảnh hoặc bảng không bảo đảm cải thiện trung bình: hợp nhất cố định có thể ưu tiên sai phương thức đối với một số loại câu hỏi.

![Hình 6.1. Recall@5 và Hit@5 trên 420 câu MultiModalQA](assets/measurements/retrieval_current.png)

Hình 6.1. Recall@5 và Hit@5 trên 420 câu MultiModalQA

Bảng 6.5. Loại bỏ kênh trong native hybrid

| Cấu hình | Recall@5 (%) | Điều kiện giữ nguyên |
|---|---|---|
| Đủ kênh | 65,82 | Cùng nguồn, trọng số còn lại và thứ hạng kênh |
| Không đóng góp kênh ảnh | 72,67 | Cùng nguồn, trọng số còn lại và thứ hạng kênh |
| Không đóng góp kênh bảng | 36,94 | Cùng nguồn, trọng số còn lại và thứ hạng kênh |

Native hybrid trừ BM25 có chênh lệch Recall@5 -2,80 điểm phần trăm, CI95 [-7,29; +1,73]. Trên nhóm chỉ ảnh, mức tăng là khoảng 26,11 điểm phần trăm; trên nhóm chỉ văn bản lại giảm khoảng 66,67 điểm phần trăm. Tác động trái chiều cho thấy cần lựa chọn hoặc cân bằng phương thức theo mục tiêu, thay vì suy luận rằng nhiều kênh luôn tốt hơn. Phép loại bỏ thành phần không điều chỉnh lại trọng số sau khi xem kết quả.

## 6.4. Năm phương pháp đối sánh và hai biến thể sản phẩm

Bảng 6.6. Cấu hình trả lời và sự khác biệt phương pháp

| Mã | Cơ chế thực hiện | Phạm vi |
|---|---|---|
| B0 | Một lần trả lời không nguồn | Mốc chat không retrieval và không pixel |
| M02 | RAG: truy hồi một lần, cung cấp top-5 rồi sinh [1] | Bản điều chỉnh dùng model cloud chung; không checkpoint RAG gốc |
| M03 | ReAct-style: quyết định, đọc văn bản, quan sát, trả lời [6] | Tối đa ba quyết định và một câu trả lời; chỉ đọc nguồn đã cấp |
| M04 | MM-ReAct-style với công cụ xem ảnh thật [13] | Model vision thay các dịch vụ chuyên biệt của bài gốc |
| M05 | Magentic-One-style: sổ nhiệm vụ, chuyên gia riêng, tổng hợp [14] | Tối đa hai task, một phản hồi bổ sung; thực thi tuần tự dưới ngân sách chung |
| P0 | Workflow bằng chứng của sản phẩm, không Critic | Biến thể loại bỏ kiểm chứng |
| P1 | Cùng workflow, có Critic và cổng citation | Kiểm chứng và điều chỉnh có giới hạn |

SAKT [12] là phương pháp thứ năm trong danh mục nghiên cứu nhưng được đối sánh ở bài toán người học, không đặt vào bảng QA. M03-M05 là các bản điều chỉnh chỉ đọc: không cấp web, terminal hoặc nguồn ngoài năm tài nguyên đã khóa. Chúng giúp khảo sát cơ chế điều phối trong điều kiện kiểm soát, không phải tái lập toàn bộ môi trường hoặc framework của bài gốc.

P0/P1 sử dụng mã lập kế hoạch, tạo đáp án, Critic và cổng citation của sản phẩm được cố định cho phép đo. Repository trong bộ nhớ và nguồn truy hồi cố định được dùng để kiểm soát đầu vào. Phép đo này khác với kiểm thử đầu-cuối của API, cơ sở dữ liệu, stream và giao diện. M05 có ngữ cảnh chuyên gia riêng nhưng không đồng nhất với Agent Team sản phẩm, vốn có trạng thái task bền vững và worker đồng thời.

## 6.5. Kết quả hỏi đáp có kiểm soát

Bảng 6.7. QA lượt đo chính trên cùng 140 câu

| Cấu hình | EM (%) | F1 (%) | Có đáp án / 140 |
|---|---|---|---|
| B0 | 18,57 | 24,87 | 69/140 |
| M02 | 35,00 | 42,23 | 83/140 |
| M03 | 20,71 | 21,40 | 38/140 |
| M04 | 32,86 | 38,89 | 73/140 |
| M05 | 27,14 | 33,49 | 66/140 |
| P0 | 22,86 | 27,82 | 54/140 |
| P1 | 27,14 | 31,64 | 64/140 |

Bảng 6.7 là kết quả vận hành trên toàn bộ 140 câu của mỗi cấu hình, không phải độ đúng có điều kiện trên riêng các câu đã cung cấp được đáp án. Độ phủ đầu ra khác nhau giữa các cấu hình; do đó các điểm phản ánh đồng thời khả năng tạo đáp án và mức khớp với tham chiếu. Không coi một đầu ra có cấu trúc hoặc có citation là mặc nhiên đúng nội dung.

![Hình 6.2. EM và F1 vận hành của bảy cấu hình QA](assets/measurements/qa_current.png)

Hình 6.2. EM và F1 vận hành của bảy cấu hình QA

M02 đạt EM 35,00% và F1 42,23%, cao hơn B0 là 18,57% và 24,87%. M04 đạt F1 38,89%, cao hơn M03 là 21,40% trong phép đo có nhu cầu ảnh. M05 đạt F1 33,49%; kết quả này không chứng minh điều phối nhiều chuyên gia luôn tốt hơn quy trình RAG một lần. Độ phức tạp bổ sung chỉ có ý nghĩa khi đem lại giá trị nhiệm vụ tương xứng.

Bảng 6.8. Chênh lệch F1 ghép cặp theo cụm nguồn

| So sánh | Chênh lệch (điểm %) | CI95 (điểm %) |
|---|---|---|
| RAG so với chat không nguồn | 17,36 | [8,98; 25,90] |
| Có công cụ ảnh so với chỉ văn bản | 17,49 | [11,88; 23,44] |
| Có Critic so với bỏ Critic | 3,81 | [-2,49; 10,11] |
| Nhóm chuyên gia so với RAG | -8,74 | [-15,64; -1,64] |

P1 cao hơn P0 khoảng 3,81 điểm F1 nhưng CI95 [-2,49; +10,11] chứa 0, nên chưa kết luận khác biệt bền vững trên các nguồn mới. So sánh M04-M03 cho thấy lợi ích của khả năng đọc ảnh trong thiết kế này; kết luận không được mở rộng thành mức cải thiện của mọi mô hình vision hoặc mọi bộ dữ liệu.

### 6.5.1. Phân tích nhạy cảm với lần đánh giá bổ sung

Một lần đánh giá bổ sung được lưu tách với lượt chính, giữ cùng model, nguồn và giới hạn cho các khóa được chọn trước. Không chọn đáp án tốt nhất theo gold và không thay số liệu lượt đầu. Bảng 6.9 chỉ dùng để khảo sát độ nhạy của kết quả vận hành đối với quá trình thu thập; không xem là tập kiểm độc lập hoặc một lần lặp hoàn chỉnh của mọi câu.

Bảng 6.9. Kết quả bổ sung trên cùng tập 140 ID

| Cấu hình | EM (%) | F1 (%) | Diễn giải |
|---|---|---|---|
| B0 | 20,71 | 27,06 | Phân tích bổ sung; không thay lượt chính |
| M02 | 35,71 | 42,94 | Phân tích bổ sung; không thay lượt chính |
| M03 | 21,43 | 22,47 | Phân tích bổ sung; không thay lượt chính |
| M04 | 33,57 | 39,61 | Phân tích bổ sung; không thay lượt chính |
| M05 | 27,86 | 34,20 | Phân tích bổ sung; không thay lượt chính |
| P0 | 22,86 | 27,82 | Phân tích bổ sung; không thay lượt chính |
| P1 | 29,29 | 34,01 | Phân tích bổ sung; không thay lượt chính |

## 6.6. Tác tử riêng và sử dụng công cụ

Tác tử riêng được đánh giá ở hai cấp. M03 đo cơ chế chọn hành động trên bộ QA có kiểm soát; tình huống thư viện mini quan sát việc Agent sản phẩm tự đọc nguồn được cấp, sử dụng công cụ và lưu câu trả lời có trích dẫn. Hai cấp này có mục tiêu khác nhau và không cộng thành một tỷ lệ chính xác chung.

Bảng 6.10. Quan sát tác tử riêng trong sản phẩm

| Yêu cầu | Hành vi được quan sát | Kết quả được lưu |
|---|---|---|
| Xác minh giới hạn và thời hạn mượn | Agent đọc chính sách trong workspace bằng công cụ được cấp | Tối đa ba phiếu đang mở; thời hạn 14 ngày; có citation |
| Phân biệt nguồn của phát biểu | Câu trả lời gắn nguồn thay vì chỉ nêu kết luận | Có bản ghi câu trả lời và nguồn tham chiếu |
| Giới hạn tài nguyên | Ngân sách tích lũy theo lượt, không reset qua mỗi bước | Một lượt đã ghi 6.142 token vào, 306 token ra, một công cụ, ba bước |

Kết quả trên xác nhận khả năng vận hành vòng lặp có công cụ ở tình huống đã quan sát. Đánh giá này chưa là một nghiên cứu lớn về độ chính xác của Agent riêng; kiểm tra nội dung và mức hỗ trợ của từng phát biểu vẫn là tiêu chí riêng, không được suy ra từ trạng thái kết thúc của vòng lặp.

## 6.7. Phối hợp Agent Team trong sản phẩm

Yêu cầu tích hợp gồm ba công việc độc lập: kiểm tra chính sách mượn, xác minh khóa ngoại trong bảng thiết kế và kiểm tra tình trạng quyết định mức phạt. Trưởng nhóm phân công theo vai trò; thành viên có phiên thực thi và vòng công cụ riêng. Kết quả task được lưu trước khi công bố, sau đó trưởng nhóm tổng hợp các kết quả công khai. Worker không được cấp lại toàn bộ ngân sách root.

Bảng 6.11. Phân công và kết quả tình huống nhóm

| Vai trò | Công việc | Kết quả nội dung chính |
|---|---|---|
| Phân tích yêu cầu | Đọc chính sách mượn | Ba phiếu đang mở; thời hạn 14 ngày |
| Thiết kế dữ liệu | Đọc bảng khóa ngoại | Loan tham chiếu Copy/Reader; Reservation tham chiếu Book/Reader |
| Kiểm tra chất lượng | Xác minh thông số chính sách | Mức phạt mỗi ngày chưa được quyết định; không tự gán số mặc định |
| Trưởng nhóm | Tổng hợp sau khi nhận kết quả | Bản trả lời chung giữ riêng quy tắc đã biết và thông số chưa xác định |

Bảng 6.12. Tài nguyên và mức hoàn tất của tình huống nhóm

| Chỉ tiêu | Quan sát |
|---|---|
| Task có kết quả hoàn tất | 3/3 |
| Worker chồng thời gian thực thi | Ba worker |
| Token đầu vào / giới hạn | 45.235 / 64.000 |
| Token đầu ra / giới hạn | 3.016 / 10.000 |
| Công cụ / giới hạn | 6 / 8 |
| Bước thực thi | 14 |
| Lập lại kế hoạch | 0 |

Ba task hoàn tất và có đoạn thực thi chồng nhau là bằng chứng cho cơ chế phối hợp đồng thời trong tình huống này. Đây không phải phép đo tốc độ so với nhóm tuần tự hoặc lead-only, vì chưa tổ chức các đối chứng tương ứng trong cùng điều kiện. Tình huống dùng dữ liệu phát triển nội bộ và một lượt quan sát, nên không dùng để suy ra độ ổn định tổng quát hoặc xác nhận mọi phát biểu đã được thẩm định độc lập.

## 6.8. Kiểm chứng nội dung trên RAGTruth

Thành phần Critic được đánh giá trên 150 nguồn QA khác nhau thuộc official test của RAGTruth [8], mỗi nguồn một phản hồi. Việc chọn mẫu không dùng nhãn. Critic nhận nguồn và phản hồi nhưng không thấy nhãn tham chiếu; nguồn được giữ đầy đủ trong miền độ dài đã định. Phép đo thực hiện ở mức phản hồi, không thay cho đánh giá vị trí từng span.

Bảng 6.13. Chất lượng phát hiện phản hồi không được nguồn hỗ trợ

| Phương pháp | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Critic hiện tại | 74,00 | 37,70 | 95,83 | 54,12 |
| Luôn chấp nhận | 84,00 | 0,00 | 0,00 | 0,00 |
| Luôn từ chối | 16,00 | 16,00 | 100,00 | 27,59 |

![Hình 6.3. Ma trận đánh giá Critic trên 150 phản hồi RAGTruth](assets/measurements/critic_current.png)

Hình 6.3. Ma trận đánh giá Critic trên 150 phản hồi RAGTruth

Có 24 phản hồi thuộc lớp dương và 126 thuộc lớp âm. Critic ghi TP=23, FP=38, FN=1, TN=88; precision 37,70%, recall 95,83%, F1 54,12%. Recall cao cho thấy khả năng nhận diện phần lớn trường hợp cần kiểm chứng, nhưng 38 cảnh báo nhầm cho thấy chi phí của chiến lược thận trọng. Accuracy 74,00% thấp hơn mốc luôn chấp nhận 84,00% trên tập lệch nhãn; vì vậy không sử dụng accuracy riêng lẻ để khẳng định ưu thế.

Khoảng tin cậy 95% của recall là [79,76%; 99,26%], còn tỷ lệ cảnh báo nhầm 38/126 khoảng 30,16%, CI95 [22,83%; 38,66%]. Các số đo phản ánh một model và tập con công khai đã tiếp xúc trong phát triển, chưa đủ để kết luận về mọi lĩnh vực học liệu.

## 6.9. Dự đoán trạng thái người học

Dữ liệu Cognitive Tutor example được chia theo người học với seed 20261127: train 352 người và 10.074 tương tác; dev 117 người và 3.449 tương tác; test 118 người và 3.334 tương tác. Mỗi dự đoán chỉ dùng lịch sử trước tương tác đang xét. Sau khi dự đoán mới cập nhật quan sát, tránh đưa đáp án hiện tại hoặc tương lai vào đặc trưng.

SAKT được tái triển khai bằng PyTorch [12], dùng một khối attention, embedding 50 chiều, năm attention head, dropout 0,2 và Adam với learning rate 0,001. Chọn checkpoint bằng dev log loss; quá trình dừng sau 40 epoch và chọn epoch 32. Checkpoint được khóa trước khi suy luận test. Phương pháp dùng skill ID, BOS và right padding; không nhận là trọng số hoặc toolkit nguyên bản của tác giả.

Bảng 6.14. Dự đoán trên 3.334 tương tác test

| Phương pháp | AUC | Brier | Log loss |
|---|---|---|---|
| Tiên nghiệm toàn cục | 0,500000 | 0,240458 | 0,674018 |
| Tiên nghiệm kỹ năng | 0,655884 | 0,220785 | 0,632165 |
| Kết quả gần nhất | 0,622934 | 0,340909 | 4,225926 |
| Tần suất thực nghiệm | 0,644260 | 0,267645 | 1,964785 |
| Beta sản phẩm | 0,661616 | 0,227621 | 0,646094 |
| Logistic lịch sử | 0,708401 | 0,210348 | 0,607732 |
| SAKT | 0,748469 | 0,196318 | 0,575404 |

![Hình 6.4. AUC và Brier của SAKT, logistic lịch sử và Beta sản phẩm](assets/measurements/learner_current.png)

Hình 6.4. AUC và Brier của SAKT, logistic lịch sử và Beta sản phẩm

SAKT đạt AUC 0,748469 và Brier 0,196318; logistic đạt 0,708401 và 0,210348; Beta đạt 0,661616 và 0,227621. SAKT tốt hơn theo các điểm test này. Beta có cấu trúc đơn giản và dễ giải thích nhưng không được xem là phương pháp dự đoán tốt nhất từ kết quả hiện có. Chỉ số dự đoán không phải nhãn mastery đã được hiệu chuẩn hoàn chỉnh.

Bảng 6.15. Chênh lệch Brier của SAKT theo bootstrap người học

| Đối chứng | SAKT trừ đối chứng | CI95 |
|---|---|---|
| Beta sản phẩm | -0,032138 | [-0,043070477; -0,018918996] |
| Logistic lịch sử | -0,012797 | [-0,022600679; -0,000000096] |

Mỗi người học có trọng số bằng nhau trong bootstrap. Cận trên của chênh lệch SAKT-logistic rất gần 0, vì vậy cần tránh phóng đại mức chắc chắn. Bộ dữ liệu là example subset đã được dùng trong phát triển; một seed và một cấu hình chưa đại diện cho đánh giá nhiều tập kiểm độc lập. Dự đoán tương tác kế tiếp không chứng minh hành động học được đề xuất làm tăng kết quả học tập.

## 6.10. Quyết định học tập và tuân thủ ràng buộc

Đánh giá hành động dùng 32 tình huống thuộc tám họ đặc tả, kiểm chủ đề, thời lượng, độ tin cậy, căn cứ và điều kiện phê duyệt. Weakest-only chọn kỹ năng yếu nhất, due-first ưu tiên đến hạn, LLM-only sinh hành động từ cùng hồ sơ/mục tiêu, còn policy sản phẩm dùng quy tắc và trạng thái người học. Nhãn chuẩn của phép đo là đặc tả ràng buộc, không phải nhãn tối ưu sư phạm do chuyên gia cung cấp.

Bảng 6.16. Tuân thủ đồng thời các ràng buộc hành động

| Phương pháp | Đạt / số tình huống | Tỷ lệ (%) |
|---|---|---|
| Weakest-only | 4/32 | 12,50 |
| Due-first | 4/32 | 12,50 |
| LLM-only Sonnet | 25/32 | 78,13 |
| Policy sản phẩm | 32/32 | 100,00 |

Policy đáp ứng toàn bộ các ràng buộc đã định trong bộ phát triển, trong khi LLM-only đạt 25/32. Kết quả hỗ trợ vai trò của lớp kiểm tra điều kiện trong việc tạo hành động hợp lệ. Nó chưa chứng minh tính hữu ích sư phạm, thời điểm học tối ưu hoặc mức tiến bộ của người dùng; các mục tiêu đó cần đánh giá với chuyên gia và người học thực.

## 6.11. Tổng hợp và phạm vi kết luận

Bảng 6.17. Tổng hợp theo ba trọng tâm đề tài

| Trọng tâm | Kết quả được ghi nhận | Phạm vi kết luận |
|---|---|---|
| Học liệu đa phương thức | 420 câu truy hồi; 140 câu QA x7 cấu hình; ảnh và bảng gốc | Tác động phụ thuộc dạng câu hỏi và cấu hình hợp nhất |
| AI đa tác tử tự chủ | Vòng công cụ có giới hạn; task độc lập; ba worker chồng thời gian trong tình huống tích hợp | Xác nhận cơ chế thực thi; không chứng minh nhóm luôn hơn một tác tử |
| Quyết định học tập cá nhân | Dự đoán lịch sử người học và tuân thủ ràng buộc hành động | Phân biệt khả năng dự đoán, hợp lệ hành động và hiệu quả học tập |

Đánh giá giữ riêng ba tầng: đo chất lượng thành phần, đối sánh QA có kiểm soát và quan sát tích hợp sản phẩm. Model cố định được dùng cho bảng QA; chế độ Auto của sản phẩm phục vụ vận hành và không được ghép vào cùng bảng như thể cùng mô hình. Các lượt dùng model khác không thay thế số liệu của lượt chính.

Phạm vi nghiên cứu gồm các tập con công khai và tình huống phát triển. Các bản điều chỉnh khác phương pháp gốc về môi trường, công cụ hoặc cách triển khai; P0/P1 không đại diện cho toàn bộ vòng đời của Agent Team. Độ phủ đáp án giữa các cấu hình khác nhau, nên EM/F1 được diễn giải là chỉ số vận hành trên toàn mẫu, không là độ đúng có điều kiện của một bộ đáp án đầy đủ. Phân tích khám phá và quan sát một tình huống không thiết lập quan hệ nhân quả hoặc mức sẵn sàng triển khai quy mô lớn.

# CHƯƠNG 7. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1. Kết quả đạt được

Đề tài xây dựng TheDocAI như một hệ thống web tích hợp quản lý học liệu, hỏi đáp có bằng chứng, tác tử độc lập, nhóm tác tử và hỗ trợ quyết định học tập cá nhân. Học liệu văn bản, bảng và ảnh được gắn nguồn và định vị; quyền, lịch sử và bộ nhớ được phân tách theo người dùng, workspace và tác tử. Các bề mặt tương tác dùng chung dịch vụ nền nhưng giữ mục tiêu và phạm vi riêng.

Kết quả nghiên cứu gồm phép đo truy hồi trên 420 câu MultiModalQA, đối sánh bảy cấu hình QA trên cùng 140 câu, kiểm chứng 150 phản hồi RAGTruth, dự đoán trên 3.334 tương tác test của 118 người học và bộ 32 tình huống quyết định. Tình huống nhóm quan sát ba thành viên thực thi độc lập và có thời gian chồng nhau trong ngân sách chung. Mỗi kết quả được diễn giải đúng nhiệm vụ và đơn vị đánh giá.

## 7.2. Đóng góp của đề tài

Đóng góp chính là kiến trúc tích hợp bằng chứng đa phương thức, vòng tác tử có quyền và ngân sách, trạng thái task bền vững và quyết định học tập có căn cứ. So với chat sinh văn bản thông thường, hệ thống bổ sung truy xuất nguồn có định vị, kiểm chứng trước công bố, thực thi công cụ theo phạm vi và tách trạng thái người học khỏi nội dung đối thoại.

Nhóm tác tử không được hiện thực bằng việc một model viết nhiều vai trong cùng câu trả lời. Trưởng nhóm phụ trách phân công và tổng hợp; thành viên có ngữ cảnh thực thi riêng, công việc được claim và kết quả được lưu độc lập. Cơ chế này tạo khả năng quan sát và kiểm soát quy trình, còn lợi ích chất lượng phải được đánh giá bằng số liệu thay vì suy từ số lượng thành viên.

Các phép đo cung cấp những kết luận có điều kiện: RAG có nguồn tốt hơn chat không nguồn trong lượt QA chính; công cụ ảnh hữu ích cho thiết kế có nhu cầu thị giác; SAKT dự đoán tốt hơn Beta theo các chỉ số test; lớp ràng buộc giúp bảo đảm hành động học đáp ứng đặc tả. Đồng thời, số liệu không hỗ trợ khẳng định nhiều tác tử hoặc hợp nhất mọi phương thức luôn tốt hơn cấu hình đơn giản.

## 7.3. Phạm vi nghiên cứu

Thực nghiệm dựa trên các tập con công khai đã tiếp xúc trong phát triển, các adapter được điều chỉnh và một số tình huống tích hợp. Phạm vi đó khác một đánh giá đa miền trên tập kiểm mới hoặc một thử nghiệm quy mô lớn với người học. Các khoảng tin cậy và phép phân tích độ nhạy giúp lượng hóa sự bất định nhưng không loại bỏ giới hạn chọn mẫu và khác biệt môi trường.

Dự đoán kết quả làm bài và tuân thủ ràng buộc chưa phải bằng chứng về hiệu quả học tập có tính nhân quả. Kiểm chứng response-level chưa thay cho đánh giá span-level hoặc thẩm định sư phạm. Quy trình Agent Team đã có bằng chứng thực thi trong tình huống quan sát, nhưng chưa suy ra ưu thế tốc độ hoặc chất lượng trước mọi cấu hình lead-only và tuần tự.

## 7.4. Hướng nghiên cứu tiếp nối

Hướng tiếp nối gồm tập trung truy hồi theo phương thức của câu hỏi, kiểm chứng có hiệu chuẩn để cân bằng phát hiện và cảnh báo nhầm, giảm ngữ cảnh lặp giữa các tác tử và đo các đối chứng điều phối trong cùng ngân sách. Đánh giá cần mở rộng sang tập kiểm độc lập và nhiều seed, đồng thời công bố rõ các điều chỉnh so với phương pháp gốc.

Đối với cá nhân hóa, cần bổ sung nhãn hành động từ chuyên gia và nghiên cứu người học tự nguyện với đối chứng phù hợp. Từ đó mới xem xét tác động đến mức độ ghi nhớ, thời gian học, khả năng hoàn thành mục tiêu và mức chấp nhận khuyến nghị. Các kết quả hiện tại là cơ sở kỹ thuật và thực nghiệm cho bước đánh giá này.

## 7.5. Kết luận

TheDocAI hiện thực một cách tiếp cận tự chủ có kiểm soát cho phân tích học liệu đa phương thức và hỗ trợ quyết định học tập cá nhân. Giá trị của đề tài nằm ở sự liên kết giữa bằng chứng, quyền thực thi, trạng thái phối hợp và thông tin người học trong một sản phẩm thống nhất. Báo cáo phân biệt kết quả hiện thực, chất lượng đo được và hiệu quả học tập cần nghiên cứu, tạo cơ sở minh bạch cho việc sử dụng và phát triển hệ thống.

# TÀI LIỆU THAM KHẢO

[1] P. Lewis và cộng sự, “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,” NeurIPS, 2020. https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html. Truy cập 26/10/2026.

[2] W. Chen, H. Hu, X. Chen, P. Verga và W. Cohen, “MuRAG: Multimodal Retrieval-Augmented Generator for Open Question Answering over Images and Text,” EMNLP, 2022, tr. 5558–5570. DOI: 10.18653/v1/2022.emnlp-main.375. https://aclanthology.org/2022.emnlp-main.375/.

[3] A. Talmor và cộng sự, “MultiModalQA: Complex Question Answering over Text, Tables and Images,” ICLR, 2021. https://arxiv.org/abs/2104.06039; dữ liệu và mô tả từ tác giả: https://allenai.github.io/multimodalqa/.

[4] A. Asai, Z. Wu, Y. Wang, A. Sil và H. Hajishirzi, “Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection,” ICLR, 2024. https://openreview.net/forum?id=hSyW5go0v8.

[5] S.-Q. Yan, J.-C. Gu, Y. Zhu và Z.-H. Ling, “Corrective Retrieval Augmented Generation,” arXiv:2401.15884, 2024. https://arxiv.org/abs/2401.15884.

[6] S. Yao và cộng sự, “ReAct: Synergizing Reasoning and Acting in Language Models,” ICLR, 2023. https://arxiv.org/abs/2210.03629.

[7] A. Radford và cộng sự, “Learning Transferable Visual Models From Natural Language Supervision,” ICML, 2021. https://proceedings.mlr.press/v139/radford21a.html.

[8] C. Niu và cộng sự, “RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models,” ACL, 2024, tr. 10862–10878. DOI: 10.18653/v1/2024.acl-long.585. https://aclanthology.org/2024.acl-long.585/.

[9] C.-Y. Chang và cộng sự, “MAIN-RAG: Multi-Agent Filtering Retrieval-Augmented Generation,” ACL, 2025, tr. 2607–2622. DOI: 10.18653/v1/2025.acl-long.131. https://aclanthology.org/2025.acl-long.131/.

[10] CAHLR, “pyBKT examples: Cognitive Tutor example ct.csv,” revision fc592907f41dfa0e71742ed1d24f1f6df08e1ad1. https://github.com/CAHLR/pyBKT-examples/tree/fc592907f41dfa0e71742ed1d24f1f6df08e1ad1/data.

[11] D. Chen, A. Fisch, J. Weston và A. Bordes, “Reading Wikipedia to Answer Open-Domain Questions,” ACL, 2017, tr. 1870–1879. DOI: 10.18653/v1/P17-1171. https://aclanthology.org/P17-1171/.



[12] Shalini Pandey; George Karypis, "A Self-Attentive model for Knowledge Tracing," Proceedings of the 12th International Conference on Educational Data Mining (EDM 2019), 2019. https://arxiv.org/abs/1907.06837

[13] Zhengyuan Yang; Linjie Li; Jianfeng Wang; Kevin Lin; Ehsan Azarnasab; Faisal Ahmed; Zicheng Liu; Ce Liu; Michael Zeng; Lijuan Wang, "MM-REACT: Prompting ChatGPT for Multimodal Reasoning and Action," arXiv preprint, 2023. https://arxiv.org/abs/2303.11381

[14] Adam Fourney; Gagan Bansal; Hussein Mozannar; Cheng Tan; Eduardo Salinas; Erkang (Eric) Zhu; Friederike Niedtner; Grace Proebsting; Griffin Bassman; Jack Gerrits; Jacob Alber; Peter Chang; Ricky Loynd; Robert West; Victor Dibia; Ahmed Awadallah; Ece Kamar; Rafah Hosn; Saleema Amershi, "Magentic-One: A Generalist Multi-Agent System for Solving Complex Tasks," arXiv preprint, 2024. https://arxiv.org/abs/2411.04468
