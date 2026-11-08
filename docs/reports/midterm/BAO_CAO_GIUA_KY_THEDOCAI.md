# CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI VÀ BÀI TOÁN NGHIÊN CỨU

## 1.1. Giới thiệu đề tài

Đề tài “Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân” nghiên cứu cách tổ chức một trợ lý học tập có khả năng phối hợp nhiều vai trò xử lý, làm việc trên nguồn học liệu cụ thể và đưa ra đề xuất có căn cứ. Sản phẩm hiện thực mang tên TheDocAI, cung cấp môi trường web để quản lý học liệu, đặt câu hỏi, kiểm tra trích dẫn, tạo nội dung ôn tập và xem đề xuất học tiếp. Trọng tâm nghiên cứu không nằm ở việc bổ sung thật nhiều tính năng web, mà ở mối liên hệ giữa thu thập bằng chứng, kiểm chứng nhận định và lựa chọn hành động học tập.

Một câu hỏi học tập phức tạp thường vượt quá khả năng của thao tác tìm đoạn văn gần nghĩa rồi đưa toàn bộ đoạn đó cho mô hình ngôn ngữ. Người học có thể yêu cầu đối chiếu bài giảng, đọc bảng tính, giải thích hình minh họa, phân biệt mâu thuẫn giữa nguồn và lập kế hoạch phù hợp với lịch sử làm bài. Mỗi yêu cầu đặt ra một loại điều kiện đúng khác nhau: dữ kiện phải có nguồn; hình phải được hiểu từ dữ liệu ảnh; bảng phải giữ cấu trúc; đề xuất cá nhân phải dựa trên quan sát của đúng người học. Một câu trả lời trôi chảy chưa đáp ứng đồng thời các điều kiện này.

Báo cáo giữa kỳ trình bày bài toán nghiên cứu, cơ sở lý thuyết, quá trình phân tích và thiết kế, kết quả hiện thực cùng các thực nghiệm đến ngày 26/10/2026; phần kiến trúc Chat được cập nhật đến ngày 02/11/2026. Nội dung tập trung vào ba vấn đề: phối hợp tác tử có kiểm soát, khai thác bằng chứng đa phương thức và đề xuất hành động học tập dựa trên trạng thái cá nhân. Chất lượng của từng thành phần được đánh giá bằng các phép đo tương ứng trong Chương 6; cập nhật kiến trúc không làm thay đổi kết quả thực nghiệm đã ghi nhận.

## 1.2. Lý do chọn đề tài

Học liệu số có thể gồm văn bản trong PDF, trang slide, bảng dữ liệu, ảnh chứa sơ đồ và bản ghi âm. Nếu tất cả được chuyển thành một chuỗi văn bản, thông tin về bố cục, quan hệ hàng–cột và nội dung thị giác có thể bị mất. Ngược lại, chỉ gửi ảnh cho một mô hình thị giác cũng không giải quyết việc truy tìm đúng nguồn trong kho, quản lý phiên bản hoặc định vị lại bằng chứng. Vì vậy, đa phương thức cần được thể hiện xuyên suốt quá trình tiếp nhận, biểu diễn, lập chỉ mục, truy hồi và kiểm chứng.

Về tương tác học tập, người dùng cần biết hệ thống đang dựa vào đâu và phần nào chưa đủ căn cứ. Một cơ chế từ chối toàn bộ bằng câu mẫu có thể an toàn về hình thức nhưng làm mất các kết luận đã được nguồn hỗ trợ. Đề tài lựa chọn hướng trả lời từng phần có kiểm chứng: giữ phần có căn cứ, nêu đúng khoảng trống và chỉ đề xuất hành động thay thế trong giới hạn cho phép.

Về cá nhân hóa, lịch sử hội thoại không tự trở thành bằng chứng đánh giá năng lực. Hệ thống cần phân biệt lời người dùng tự kể, kết quả quiz được máy chủ chấm và tự đánh giá flashcard. Chỉ khi số quan sát, mức tin cậy và chủ đề phù hợp mới có thể xếp hạng hành động học tập. Khi chưa đủ dữ liệu, đề xuất bài chẩn đoán ngắn phù hợp hơn việc khẳng định người học yếu một khái niệm cụ thể.

## 1.3. Mục tiêu và câu hỏi nghiên cứu

### 1.3.1. Mục tiêu tổng quát

Xây dựng và đánh giá một kiến trúc Evidence–Critic Multi-Agent RAG có mức tự chủ được ràng buộc bởi bằng chứng, quyền truy cập và ngân sách thực thi; từ đó hỗ trợ phân tích học liệu đa phương thức và đề xuất bước học tiếp có thể giải thích, truy vết và phê duyệt.

### 1.3.2. Mục tiêu cụ thể

- Xây dựng biểu diễn bằng chứng thống nhất, giữ nguồn, phiên bản, modality và vị trí như trang, vùng ảnh, sheet/ô hoặc khoảng thời gian.
- Tổ chức bốn vai trò: điều phối; thu thập bằng chứng đa phương thức; kiểm chứng; quyết định học tập có điều kiện.
- Bảo toàn đường Chat đơn giản và RAG một bước; chỉ khởi chạy quy trình đa tác tử khi yêu cầu cần nhiều bước hoặc trạng thái người học.
- Kiểm tra các nhận định factual trước phát hành; giới hạn số vòng sửa và truy hồi bổ sung; lưu được kết quả và dấu vết thực thi.
- Mô hình hóa tín hiệu học tập có nguồn, xếp hạng hành động và yêu cầu phê duyệt với thay đổi dài hạn hoặc hành động cần đồng ý.
- Xây dựng protocol thực nghiệm có cấu hình khóa, dữ liệu tách biệt, kết quả lỗi và giới hạn kết luận rõ ràng.

:::table Câu hỏi nghiên cứu và bằng chứng cần thu thập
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

## 1.6. Ý nghĩa và đóng góp dự kiến

Về kỹ thuật, đề tài tích hợp thông tin xuất xứ đa phương thức, kế hoạch thực thi có kiểu, kiểm chứng nhận định, lưu trạng thái và cơ chế phê duyệt trong một ứng dụng học tập. Về nghiên cứu, nhóm khảo sát mối quan hệ giữa chất lượng đầu ra và chi phí điều phối, qua đó xác định điều kiện sử dụng phù hợp cho từng thành phần.

Kế thừa hướng truy hồi ảnh và văn bản của MuRAG [2], đề tài mở rộng chuỗi xử lý sang định vị bằng chứng trong học liệu, kiểm chứng nội dung và hỗ trợ lựa chọn hành động học tập cá nhân. Sự kết hợp này được khảo sát trong môi trường học liệu do người dùng quản lý và được đánh giá qua các thí nghiệm thành phần.

## 1.7. Bố cục báo cáo

Chương 1 giới thiệu bài toán và mục tiêu nghiên cứu. Chương 2 trình bày cơ sở lý thuyết và các công trình liên quan. Chương 3 phân tích yêu cầu và đặc tả ca sử dụng. Chương 4 trình bày kiến trúc, thuật toán và thiết kế cơ sở dữ liệu. Chương 5 mô tả hiện thực, giao diện và các nhóm API. Chương 6 tổng hợp thực nghiệm và đánh giá kết quả. Chương 7 trình bày tiến độ, kế hoạch hoàn thiện và kết luận.

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ NGHIÊN CỨU LIÊN QUAN

## 2.1. Mô hình ngôn ngữ lớn và sinh có tăng cường truy hồi

Mô hình ngôn ngữ lớn sinh văn bản theo ngữ cảnh nhưng không mặc định cung cấp xuất xứ cho từng nhận định. RAG kết hợp mô hình sinh với bộ nhớ truy hồi bên ngoài [1]. Trong bài toán của đề tài, kho học liệu theo workspace đóng vai trò nguồn có thể cập nhật và kiểm quyền; đầu ra cần giữ liên kết về đơn vị bằng chứng, không chỉ dựa vào tri thức nằm trong tham số model.

Ở mức hệ thống, chất lượng RAG phụ thuộc cả truy hồi và diễn giải. Một đoạn gần nghĩa chưa chắc chứa đáp án; một nguồn đúng vẫn có thể bị mô hình đọc sai. Do đó, nhóm phân biệt truy hồi được tài liệu liên quan, trích đúng vị trí và xác minh nhận định. Ba điều kiện được đo riêng, thay vì coi có marker trích dẫn là đã đúng về nội dung.

## 2.2. Truy hồi thưa, truy hồi vector và hợp nhất thứ hạng

Truy hồi thưa phù hợp với từ khóa, tên thuật ngữ và các giá trị cần đối sánh chính xác. Truy hồi vector hỗ trợ nhận diện những cách diễn đạt tương đương về ngữ nghĩa. TheDocAI sử dụng PostgreSQL Full Text Search với chỉ mục GIN cho kênh từ vựng; tên định danh tương thích của kênh là `bm25`. Bộ BM25 viết bằng Python được sử dụng trong cấu hình đối chứng hoặc dự phòng có điều kiện.

Các kênh có thang điểm khác nhau nên hệ thống kết hợp theo thứ hạng thay vì cộng trực tiếp điểm cosine với điểm full-text. Công thức weighted Reciprocal Rank Fusion được dùng để mô tả nguyên tắc hợp nhất:

:::equation RRF(d) = Σ_c w_c / (k + rank_c(d))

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

Quyết định gồm action, concept, thời lượng, priority, lý do và phương án thay thế. Chất lượng quyết định có nhiều tầng: hợp lệ về quyền và ngân sách; tuân thủ yêu cầu; được chuyên gia đánh giá phù hợp; và có tác động học tập đo được. Giữa kỳ mới có bằng chứng cho một phần các tầng đầu, chưa có cơ sở suy ra tầng hiệu quả giáo dục.

## 2.7. Tổng hợp nghiên cứu liên quan

:::table Vị trí của đề tài so với các hướng liên quan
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

Nhóm lựa chọn năm phương pháp ở các giai đoạn phát triển của hỏi đáp có truy hồi: DrQA, RAG, Self-RAG, CRAG và MAIN-RAG. DrQA kết hợp truy hồi TF-IDF với bộ đọc xác định đoạn đáp án trong Wikipedia [11]. RAG sử dụng truy hồi ngoài mô hình để hỗ trợ sinh; Self-RAG bổ sung tín hiệu tự phản hồi; CRAG đánh giá kết quả truy hồi để điều chỉnh xử lý; MAIN-RAG phân công nhiều tác tử lọc tài liệu. Sự khác biệt này tạo cơ sở phân tích vai trò của bộ truy hồi, bộ kiểm chứng và điều phối trong phương pháp đề xuất.

:::table Phạm vi đối chiếu năm phương pháp nghiên cứu
| Phương pháp | Cơ chế tham khảo | Phân biệt với TheDocAI | Trạng thái giữa kỳ |
|---|---|---|---|
| DrQA, 2017 [11] | Truy hồi TF-IDF và bộ đọc trích đoạn | B1 dùng BM25 với LLM sinh, khác bộ đọc DrQA | Đã khảo sát; chưa có kết quả tái lập DrQA |
| RAG, 2020 [1] | Bộ truy hồi kết hợp mô hình sinh | B2 là triển khai vector RAG với API LLM | Có cấu hình nội bộ; chưa tái lập checkpoint gốc |
| Self-RAG, 2024 [4] | Học truy hồi và tự phản hồi | Critic tại runtime khác reflection token được huấn luyện | Đã vận dụng nguyên tắc; chưa tái lập mô hình gốc |
| CRAG, 2024 [5] | Đánh giá truy hồi và sửa sai | Hệ thống giới hạn nguồn nội bộ và số vòng sửa | Đã khảo sát; chưa có đối sánh tái lập đầy đủ |
| MAIN-RAG, 2025 [9] | Tác tử lọc bằng chứng thích ứng | P3 bổ sung DAG, hồ sơ và phê duyệt học tập | Đã khảo sát; chưa có kết quả tái lập MAIN-RAG |

Đánh giá kiến trúc nội bộ giữ cùng mô hình sinh để khảo sát tác động của quy trình. Đối sánh checkpoint gốc được tổ chức thành một nhóm riêng vì mỗi phương pháp có bộ đọc, tham số và điều kiện đầu vào khác nhau. Với dữ liệu đa phương thức, các phương pháp chỉ nhận văn bản được đánh giá trên biểu diễn văn bản chung hoặc nhóm câu phù hợp. Kế hoạch xác minh mã nguồn, checkpoint và điều kiện chạy được tiếp tục sau giữa kỳ.

## 2.8. Khoảng trống và định hướng tiếp cận

Khoảng trống nhóm lựa chọn là sự phối hợp giữa bằng chứng có định vị, kiểm chứng nhận định và quyết định học tập có ràng buộc trong cùng một workflow. Bài toán chưa được giải quyết chỉ bằng một tập prompt: còn cần hợp đồng dữ liệu, quản lý phiên bản, điều kiện phát hành và kiểm soát side effect. Tuy nhiên, tính đầy đủ kỹ thuật cũng chưa đủ chứng minh hiệu quả của kiến trúc.

Định hướng đánh giá gồm đối sánh với Direct LLM, truy hồi đơn kênh và Hybrid RAG, đồng thời khảo sát riêng vai trò của đồ thị, bằng chứng đa phương thức và Critic. Phân tích loại bỏ thành phần giúp xác định mức đóng góp về chất lượng, độ trễ và chi phí của từng cơ chế.

# CHƯƠNG 3. PHÂN TÍCH YÊU CẦU VÀ ĐẶC TẢ CA SỬ DỤNG

## 3.1. Bối cảnh sử dụng và tác nhân

Hệ thống phục vụ người học quản lý nguồn và tự học trong từng workspace. Workspace là ranh giới cộng tác và cấp quyền trên học liệu; dữ liệu người học, bộ nhớ cá nhân và Agent Run còn có ranh giới sở hữu riêng. Một thành viên được xem tài liệu chung không mặc nhiên được xem mọi kết quả đánh giá hoặc quyết định riêng của thành viên khác.

:::table Tác nhân và phạm vi trách nhiệm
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

![Sơ đồ ca sử dụng tổng quan và các tác nhân của TheDocAI](../../uml/report/figures/report_21_use_cases.png)

## 3.2. Yêu cầu chức năng theo mục tiêu nghiên cứu

:::table Các nhóm yêu cầu chức năng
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

Quản lý tài khoản, cấu hình mô hình và thông báo cung cấp nền tảng vận hành cho các chức năng nghiên cứu. Hệ thống được phân tích thành 54 ca sử dụng, trình bày tại Mục 3.8. Các thao tác API hiện thực những chức năng này được mô tả trong Mục 5.9.

## 3.3. Yêu cầu phi chức năng và điều kiện kiểm chứng

### 3.3.1. Bảo mật và cô lập dữ liệu

Mỗi request được bảo vệ phải có phiên access hợp lệ, sid còn hiệu lực và user đang hoạt động. Tài nguyên workspace cần membership hiện hành; mutation cần vai trò phù hợp. Dữ liệu bộ nhớ, learner profile và trace cá nhân phải được scope theo user đã xác thực, không theo người tạo conversation dùng chung. Object media còn cần kiểm namespace owner/artifact, không chỉ kiểm hàng metadata ở database.

:::table Ranh giới chia sẻ và sở hữu tài nguyên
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

Các chỉ số hiệu năng quan tâm gồm thời gian đến token đầu tiên, độ trễ p50/p95 và khả năng phục vụ đồng thời. Giới hạn thời gian cấu hình kiểm soát tài nguyên của từng lượt chạy; đánh giá tải lớn được bố trí trong giai đoạn sau giữa kỳ.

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

Dữ liệu của hệ thống được tổ chức theo các miền danh tính, học liệu, hội thoại, tác tử, học tập và bộ nhớ cá nhân. PostgreSQL lưu thông tin nghiệp vụ, vector và trạng thái xử lý; MinIO lưu tệp gốc và tài sản đa phương thức; Neo4j hỗ trợ quan hệ đồ thị. Redis được tách thành bộ nhớ đệm và hạ tầng hàng đợi. Thiết kế quan hệ gồm 57 bảng với 105 ràng buộc khóa ngoại, được trình bày chi tiết tại Mục 4.13.

:::table Các miền dữ liệu chính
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

Giao diện lập trình gồm 238 thao tác HTTP trên 203 URL, sử dụng 202 lược đồ OpenAPI để biểu diễn dữ liệu yêu cầu và phản hồi. Các nhóm chức năng gồm danh tính, workspace, học liệu, Chat, Agent, Study, bộ nhớ và quản trị. Các đường OAuth cũ và RAG tương thích được phân biệt với những API phục vụ luồng sử dụng chính.

## 3.7. Tiêu chí nghiệm thu giữa kỳ

Mục tiêu giữa kỳ gồm xác lập phương pháp, hiện thực nguyên mẫu tích hợp, tổ chức thực nghiệm thành phần và xây dựng kế hoạch hoàn thiện. Việc đánh giá được phân thành chất lượng kỹ thuật, chất lượng câu trả lời và chất lượng quyết định học tập. Các kết quả được tổng hợp tại Chương 6 theo phạm vi của từng phép đo.

## 3.8. Đặc tả chi tiết các ca sử dụng

Các ca sử dụng được tổ chức theo nhóm nghiệp vụ. Mỗi đặc tả xác định tác nhân, tiền điều kiện, sự kiện kích hoạt, luồng chính, ngoại lệ, hậu điều kiện và quy tắc xử lý. Nhóm tương thích cuối chương mô tả các giao diện cũ còn được duy trì trong mã nguồn.

:::usecases

# CHƯƠNG 4. KIẾN TRÚC VÀ PHƯƠNG PHÁP ĐỀ XUẤT

## 4.1. Kiến trúc tổng thể và ba trọng tâm

TheDocAI được tổ chức như một ứng dụng web với backend phân mô-đun và các worker theo hàng đợi. Frontend React/TypeScript giao tiếp FastAPI qua REST/SSE. Các dịch vụ nghiệp vụ dùng chung lớp kiểm quyền, phạm vi nhà cung cấp và kho lưu trữ. Bốn tác tử được hiện thực thành các vai trò trong bộ điều phối chung, sử dụng hợp đồng dữ liệu và hạ tầng xử lý thống nhất.

Ba trọng tâm được nối theo chuỗi: biểu diễn và truy hồi học liệu đa phương thức cung cấp bằng chứng; các Agent điều phối và kiểm chứng quá trình phân tích; learner state có nguồn hỗ trợ lựa chọn hành động học tiếp. Hạ tầng upload, kho tệp, model routing và UI là lớp thực thi để chuỗi này có thể vận hành và quan sát.

![Kiến trúc tổng thể TheDocAI](assets/architecture.png)

## 4.2. Tiền xử lý và công bố chỉ mục đa phương thức

### 4.2.1. Tiếp nhận và chuẩn hóa nguồn

Nguồn được đưa vào bằng multipart, presigned upload hoặc URL được chấp nhận. Admission kiểm quyền, định dạng, kích thước và checksum. Worker tạo biểu diễn canonical schema v2 từ parser-native page/block; chỉ dùng Markdown fallback khi không có cấu trúc tốt hơn. Tệp gốc vẫn được giữ để đối chiếu.

Docling xử lý cấu trúc PDF số, DOCX, PPTX và XLSX. Ảnh hoặc trang scan dùng Tesseract Best theo ngôn ngữ, có PP-OCRv5 mobile fallback; PPStructureV3 là chế độ tùy chọn cho cấu trúc scan. Audio ưu tiên đường ASR cấu hình của user, sau đó local faster-whisper theo policy. Không dùng LLM để tự viết lại dữ kiện trong bước làm sạch.

:::table Phạm vi nguồn đầu vào và biểu diễn bằng chứng
| Nhóm nguồn | Định dạng tiếp nhận | Biểu diễn và định vị | Giới hạn |
|---|---|---|---|
| Tài liệu | pdf, docx, pptx, xlsx | Văn bản, bảng, ảnh; trang/slide/sheet/ô khi parser cung cấp | Chất lượng phụ thuộc cấu trúc; PDF scan cần OCR |
| Ảnh | jpg, jpeg, png, bmp, tif, tiff, webp, gif | Pixel, OCR và asset ảnh; vùng bao và neo chunk | Tiếp nhận ảnh không đồng nghĩa hiểu chuyển động GIF hoặc mọi kiểu TIFF |
| Văn bản/cấu trúc | txt, md, csv, json, rtf, odt, html, xhtml | Đoạn, mục, bảng hoặc dữ liệu chuẩn hóa | HTML/URL chịu kiểm soát truy cập; dữ kiện số và phủ định được giữ |
| Âm thanh | mp3, wav, ogg, oga, flac, m4a, aac, opus | Bản phiên âm và đoạn có mốc thời gian | Khai thác qua ASR, chưa có embedding waveform |
| Nguồn trực tuyến | URL nội dung và YouTube transcript | Văn bản, URL và thông tin xuất xứ | Transcript phụ thuộc khả năng cung cấp; không tải video đầu vào |
| Video mới | Không thuộc nhóm tiếp nhận hiện hành | Chỉ giữ đường tương thích cho dữ liệu cũ | Upload mới bị vô hiệu hóa |

Cấu hình tiếp nhận gồm 28 phần mở rộng, với giới hạn mặc định 50 MiB mỗi tệp. Kiểm định dạng và cấu trúc diễn ra trước công bố chỉ mục; khả năng nhận một phần mở rộng được phân biệt với độ chính xác trích xuất trên nội dung cụ thể. Quét tệp độc hại có các chế độ disabled, optional và required; tại đợt kiểm tra môi trường ngày 25/10, chế độ được ghi nhận là disabled. Khi áp dụng required, lỗi kết nối bộ quét dẫn đến từ chối tiếp nhận.

![Luồng tiếp nhận, trích xuất và chuẩn hóa học liệu](../../uml/report/figures/report_04_ingestion.png)

### 4.2.2. Chunking giữ cấu trúc và định vị

Văn bản được chia theo SentenceSplitter và tokenizer của embedding model. Bảng dài chia theo hàng và lặp header; code giữ ranh giới; các đoạn quá ngân sách tokenizer phải được chia lại. Khi deduplicate nội dung chính xác, provenance vẫn lưu mọi lần xuất hiện để không mất trang hoặc vùng ảnh thứ hai.

Khối dữ liệu chuẩn hóa giữ định danh, loại nội dung, trang, vùng bao, đường dẫn mục, mốc thời gian và bộ trích xuất. Ảnh có dữ liệu pixel được gắn với đoạn trích neo để tạo trích dẫn, kể cả khi OCR không thu được văn bản. Caption được lưu như mô tả; tài sản ảnh chỉ được tạo khi có dữ liệu ảnh tương ứng.

### 4.2.3. Hai đường chỉ mục và trạng thái capability

Text embedding được lưu cùng chunk; ảnh có vector CLIP riêng từ pixel; bảng có asset/vector riêng cùng cấu trúc và locator. Chuẩn hóa/zero-padding vector ảnh vào cột lưu trữ riêng không đồng nghĩa biến nó thành embedding văn bản. Các truy vấn theo modality được mã hóa và lọc theo đúng model/kênh.

Mức sẵn sàng của các kênh văn bản, ảnh, bảng, thời gian và đồ thị được quản lý theo phiên bản. Kênh văn bản chỉ được công bố khi có đoạn trích và đủ embedding tương ứng. Lỗi ở kênh ảnh hoặc bảng được ghi nhận độc lập với chỉ mục văn bản hợp lệ. READY_BASIC thể hiện chỉ mục cơ bản, trong khi READY_ENRICHED phản ánh giai đoạn làm giàu đã hoàn tất theo điều kiện công bố.

![Luồng lập chỉ mục văn bản và asset ảnh/bảng độc lập](assets/native_index.png)

Chỉ mục đồ thị sử dụng vùng chuẩn bị, dấu mốc công bố và khóa đọc/ghi theo workspace. Định danh nguồn được giữ riêng cho từng tài liệu, kể cả khi nội dung văn bản trùng nhau. Sự nhất quán giữa PostgreSQL, Neo4j và kho đối tượng được quản lý bằng quy trình công bố và bù trừ theo phiên bản.

![Chuẩn bị, kiểm tra và công bố chỉ mục đồ thị](../../uml/report/figures/report_12_graph.png)

### 4.2.4. Các đường nạp học liệu và kiểm soát đầu vào

Ba đường tiếp nhận cùng tạo tài liệu, phiên bản nguồn và tác vụ xử lý, nhưng khác vị trí truyền dữ liệu. Upload multipart đi qua API; presigned upload truyền tệp từ trình duyệt trực tiếp tới kho đối tượng; URL tạo tác vụ để worker lấy nội dung. Trạng thái tiếp nhận chưa đồng nghĩa nguồn đã có thể được truy hồi. Chỉ sau khi trích xuất, chia đoạn và công bố chỉ mục hợp lệ, nguồn mới tham gia kênh tìm kiếm tương ứng.

:::table Cơ chế tiếp nhận và xác nhận học liệu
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

:::table Đầu ra chuẩn hóa và ví dụ định vị nguồn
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

Evidence Agent nhận scope tường minh: tài liệu được chọn, toàn bộ nguồn được phép hoặc learner-only. Không suy `None` là không có tài liệu, vì trong hợp đồng nó có thể là tất cả nguồn. Các công cụ truy hồi hỗ trợ lexical, dense, graph và native visual/table; mỗi yêu cầu chỉ sử dụng những kênh được bộ phân tuyến lựa chọn theo ý định câu hỏi.

Ở nhánh mặc định của Evidence Agent, công cụ semantic tìm kiếm bằng vector văn bản và lexical. Nhu cầu khai thác hình ảnh, bảng hoặc kết hợp nhiều phương thức được nhận diện để chọn công cụ và bật kênh tương ứng; truy vấn quan hệ có thể bổ sung graph. Do đó, nhánh Agent hiện chưa áp dụng cơ chế tự khám phá đồng thời ảnh và bảng cho mọi câu hỏi trung tính. Khả năng hỗ trợ nhiều phương thức của hệ thống được phân biệt với chính sách lựa chọn kênh trong từng lượt chạy.

Kết quả được hợp nhất, khử trùng và xếp hạng trong ngân sách. Ảnh phù hợp có thể được đưa trực tiếp vào bước soạn câu trả lời bằng mô hình thị giác. Dấu vết thực thi lưu mã kiểm tra toàn vẹn, MIME và mô tả thay cho dữ liệu base64. Với bảng, thống kê hàng, cột và tần suất giá trị được tính từ nội dung nguồn để hỗ trợ đóng gói ngữ cảnh.

:::table Hợp đồng Evidence và ý nghĩa kiểm chứng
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

![Truy hồi đa kênh, trích dẫn và kiểm chất lượng trong Standard RAG](assets/retrieval_overview.png)

### 4.3.1. Phân biệt các tầng phân tuyến và phạm vi tìm kiếm

Hệ thống có ba quyết định dễ bị nhầm lẫn. Complexity Router chọn đường thực thi Fast, Standard RAG hoặc Multi-Agent. Bộ điều phối RAG pattern chọn cách xử lý bằng chứng ở đường Standard RAG. Auto Model Router chọn model và tài khoản gọi API. Chúng có đầu vào, mục tiêu và điểm số riêng; chọn một model mạnh hơn không đồng nghĩa đã chọn đúng nguồn hoặc đã chạy kiểm chứng claim.

Trong Standard RAG thông thường, kế hoạch pattern được lập trước truy hồi. Sau đó, kết quả tìm kiếm được chuẩn hóa thành EvidenceBundle để các pattern dùng lại. Nhánh tool trả về ngữ cảnh tài liệu chính xác có thể bỏ qua bước lập kế hoạch và truy hồi lặp nhằm giữ nguyên bằng chứng của tool. Đường P3 có kế hoạch DAG, Evidence Agent và Critic riêng; không mặc nhiên chạy toàn bộ bộ điều phối chín pattern rồi tiếp tục chạy P3.

Scope được xác định trước khi tìm kiếm. Workspace và tài liệu được lọc tại truy vấn; danh sách kết quả còn được kiểm lại trước đóng gói ngữ cảnh. Chat sử dụng một luồng kết hợp học liệu và AI. Giao diện chặn gửi khi danh mục được chọn không có tài liệu; đối với lời gọi API trực tiếp, document_ids rỗng hoặc không được truyền được chuẩn hóa thành phạm vi tài liệu được phép trong workspace. Danh sách có ID cụ thể tiếp tục giới hạn truy hồi vào các nguồn hợp lệ đó. Trong hợp đồng Agent, learner-only là phạm vi tường minh, không được suy ra chỉ vì document_ids có giá trị None.

### 4.3.2. Các kênh truy hồi và ý nghĩa điểm ban đầu

:::table Kênh truy hồi và loại tín hiệu xếp hạng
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

:::equation RRF(d) = Σ_j w_j / (60 + rank_j(d))

Trong công thức, rank_j(d) bắt đầu từ 1, w_j là trọng số của kênh j và 60 là hằng số làm mượt, không phải số lượng kết quả top-k. Giá trị mặc định trong source cho graph/vector/lexical lần lượt là 0,4/0,4/0,2; visual và table mỗi kênh 0,3 khi hoạt động. Đây là trọng số cấu hình, không phải chất lượng model đã được benchmark, cũng không bắt buộc tổng mọi trọng số bằng 1 khi số kênh thay đổi.

Ví dụ minh họa với hai ứng viên: A đứng thứ 1 ở vector và thứ 2 ở lexical; B đứng thứ 2 ở vector và thứ 1 ở lexical. Khi chỉ xét hai kênh với trọng số 0,4 và 0,2, điểm A bằng 0,4/61 + 0,2/62, xấp xỉ 0,009783; điểm B bằng 0,4/62 + 0,2/61, xấp xỉ 0,009730. A đứng trên B dù cả hai giá trị đều nhỏ. Con số 0,009783 không có nghĩa xác suất câu trả lời đúng là 0,9783%.

Khử trùng gắn với định danh chunk hoặc asset và nguồn gốc. Ảnh/bảng giữ asset ID cùng neo chunk cha để không mất modality khi hợp nhất; citation cuối vẫn cần một quan hệ nguồn hợp lệ. Chính sách của từng caller quyết định việc gom nhiều kết quả cùng chunk và bảo toàn danh sách provenance.

### 4.3.4. Candidate pool, top-k và rerank

Top-k là số bằng chứng dự kiến giữ ở tầng đang xét; không phải số lần gọi LLM và không phải số tài liệu đã đọc toàn bộ. Đường Chat giới hạn requested_top_k trong 1–20, mặc định 5, rồi yêu cầu tập ứng viên rộng hơn để không cắt mất đoạn phù hợp trước khi xếp hạng lại.

:::equation candidate_k = min(60, max(20, 3 × requested_top_k))

Đây là số Chat yêu cầu từ HybridRetriever. Bên trong retriever, pool mỗi kênh được mở rộng tiếp theo công thức min(60, max(20, 5 × top_k của retriever)). Vì vậy, với requested_top_k = 5, Chat yêu cầu 20 kết quả hợp nhất, còn một kênh có thể tìm tới 60 ứng viên trước hợp nhất. Số thực thu được còn phụ thuộc dữ liệu và kênh được bật; không phải mọi request đều có đúng 20 hoặc 60 kết quả.

Sau bước pattern, hệ thống lọc nguồn đủ liên quan và có Chunk ID tồn tại. Pool đưa vào cross-encoder được giới hạn theo cấu hình và requested_top_k; trước đó có bước hạn chế nhiều đoạn lặp từ một tài liệu che mất tài liệu khác. Source mặc định giới hạn cơ sở là 8, mở rộng tới ít nhất min(20, 2 × requested_top_k) nếu đủ ứng viên. Khi top-k bằng 5 và có đủ nguồn, pool rerank thường tới 10 thay vì luôn là 20.

Cross-encoder nhận trực tiếp cặp câu hỏi–đoạn trích, dự đoán điểm phù hợp rồi sắp lại pool. Cấu hình mặc định sử dụng cross-encoder/mmarco-mMiniLMv2-L12-H384-v1; raw logit được chuyển bằng sigmoid để tạo rerank_score. Model tải từ cache local theo mặc định, suy luận được chuyển khỏi event loop; timeout mặc định của bước gọi ở Chat là 15 giây. Nếu thiếu model, lỗi suy luận hoặc timeout, hệ thống giữ thứ tự hợp nhất làm phương án giảm cấp có ghi nhận.

:::equation rerank_score = 1 / (1 + exp(−logit))

Cross-encoder và bi-encoder thực hiện hai vai trò khác nhau: embedding được lập trước để tìm nhanh trên kho; cross-encoder chỉ chấm pool nhỏ sau truy hồi. Đường tool-context giữ thứ tự bằng chứng của tool, còn truy vấn nhắm trực tiếp bảng nguồn có thể giữ thứ tự native table và chọn đa dạng nguồn thay cho generic text rerank. Do đó, không phải mọi câu hỏi đều đi qua cross-encoder.

![Từ truy vấn đến tập bằng chứng top-k và câu trả lời có nguồn](assets/retrieval_ranking_detail.png)

### 4.3.5. Chuẩn hóa điểm, kiểm nguồn và phục hồi khi bằng chứng yếu

Đường Chat phân biệt raw_score, retrieval_score, rerank_score và relevance_score đã chuẩn hóa. Với điểm RRF nhỏ, hệ thống có thể chia cho điểm lớn nhất của tập để biểu diễn độ liên quan tương đối. Sau cross-encoder, một số tập truy vấn ghép hoặc đa ngôn ngữ được hiệu chỉnh tương đối khi thỏa điều kiện về điểm tuyệt đối hoặc độ trùng từ vựng; ngưỡng không được diễn giải như xác suất được hiệu chuẩn. Việc giữ dấu vết nguồn điểm cho phép phân tích vì sao một đoạn được giữ hoặc loại.

Mức lọc 0,30 được áp dụng trên thang relevance của đường Chat tương ứng, không lấy trực tiếp raw RRF 0,01 đem so với 0,30. Trước khi đánh số nguồn, hệ thống truy vấn lại Chunk ID thực; zero UUID hoặc định danh đồ thị không khớp không thể trở thành khóa ngoại Citation. Sau rerank và mở rộng ngữ cảnh lân cận, danh sách được kiểm lại. Khi nguồn chưa đủ, hệ thống phân biệt kết luận được học liệu hỗ trợ với kiến thức AI bổ sung; kiến thức bổ sung không được gắn citation giả hoặc trình bày như bằng chứng đã kiểm chứng trong kho. Nhánh P3 tiếp tục áp dụng chốt kiểm chứng trước khi công bố kết quả đầy đủ, từng phần hoặc từ chối.

Khi truy hồi rỗng hoặc yếu, Chat dùng một deadline chung mặc định 60 giây: có thể thử lại câu gốc nếu câu tìm kiếm đã được ngữ cảnh hóa, sau đó thực hiện tối đa một lần viết lại step-back có giới hạn 5 giây và truy hồi bằng thời gian còn lại. Graph có ngân sách riêng trong deadline chung; nếu giảm cấp, vector/lexical vẫn có thể phục vụ lượt hiện tại. Nhánh này khác vòng retrieve_more của P3, vốn do kết quả kiểm chứng và ngân sách Agent quyết định.

Sau cùng, nguồn được gán display_index cho prompt. Nội dung sinh chỉ được tham chiếu những nguồn đã cung cấp; khi lưu và hiển thị, hệ thống giữ danh tính nguồn và chỉ công bố các nguồn thực sự được dẫn. Một tập top-k tốt vẫn chỉ là tập đoạn được chọn, không đủ để kết luận đã kiểm hết tài liệu hoặc chứng minh một thông tin hoàn toàn không tồn tại trong kho.

### 4.3.6. Điều phối chín RAG pattern theo bằng chứng

QueryAnalyzer phân tích miền câu hỏi, độ phức tạp và yêu cầu về chính xác, tốc độ, chi phí hoặc ngữ cảnh hội thoại. SmartRouter thử tổ hợp định nghĩa sẵn, áp dụng luật, xếp hạng heuristic và mặc định chọn tối đa hai pattern. Nếu độ tin cậy định tuyến dưới 0,6, đường evidence-first dùng adaptive_rag dự phòng. Các prior về độ chính xác, chi phí và latency trong registry là tham số điều phối, không phải kết quả nghiên cứu đã đo cho mỗi câu hỏi.

Kế hoạch RAGExecutionPlan bất biến được lập trước truy hồi. Khi có EvidenceBundle, PatternOrchestrator thực hiện các processor theo chiến lược được chọn; đầu ra là PatternResult chứa danh sách chunk, nội dung rút gọn, cờ và metadata. Không processor nào của đường evidence-first được tự truy hồi, gọi LLM hoặc trả lời người dùng. Số truy hồi và thời gian của toàn bước được lưu để phân biệt tối ưu bằng chứng với một pipeline sinh đáp án mới.

:::table Chín pattern và hành vi thực thi trong chế độ evidence-first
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

![Kế hoạch pattern và xử lý chung một tập bằng chứng ở Standard RAG](assets/rag_patterns_detail.png)

### 4.3.7. Phân biệt điểm nguồn, kiểm chứng và độ tin cậy

:::table Các loại điểm trong vòng đời câu trả lời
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

Sau auth, ACL, guardrail và xử lý PII, Complexity Router chọn Fast, Standard RAG hoặc Multi-Agent. Fast xử lý xã giao và một số yêu cầu AI trực tiếp. Standard RAG tái sử dụng pipeline bằng chứng cho câu hỏi tài liệu một bước. Multi-Agent được dùng cho yêu cầu nhiều bước, đa nguồn hoặc quyết định học tập. Router này khác Auto Router chọn provider/model.

:::table Chính sách nguồn và thực thi của Chat thống nhất
| Tuyến xử lý | Nguồn và mục đích | Bộ nhớ/hội thoại | Công cụ và tạo ảnh |
|---|---|---|---|
| Xã giao và hội thoại | Phản hồi phù hợp ý định, không giả nguồn học liệu | Lịch sử, summary và ngữ cảnh cá nhân phù hợp | Không buộc chạy truy hồi hoặc nhiều Agent |
| Câu hỏi học liệu | Truy hồi nguồn có quyền; phân biệt nội dung có nguồn với AI bổ sung | Approved memory và graph đúng chủ thể | Công cụ tài liệu nội bộ, citation theo bằng chứng |
| Yêu cầu phức tạp | Phối hợp Agent và kiểm chứng nhận định trước công bố | Learner state có nguồn khi cần cá nhân hóa | Tool theo registry, DAG và ngân sách; hành động rủi ro cần duyệt |
| Ảnh và Study | Vision, tạo ảnh hoặc tạo sản phẩm theo yêu cầu | Kế thừa đúng hội thoại, model và nguồn được chọn | Tạo ảnh cần bật riêng; Study dùng Job và outbox |

Ảnh đính kèm trong Chat được xử lý như ngữ cảnh trực tiếp của người dùng. Câu hỏi về tài liệu trong kho vẫn đi qua truy hồi và kiểm nguồn. Các thao tác xã giao hoặc đọc metadata xác định được xử lý trực tiếp để giảm số lần gọi mô hình.

![Tiếp nhận yêu cầu Chat và phân tuyến xử lý](../../uml/report/figures/report_02_chat.png)

![Các nhánh xử lý Chat thống nhất, công cụ và ảnh đính kèm](../../uml/report/figures/report_08_chat_modes.png)

## 4.5. Vai trò và tương tác của bốn Agent

### 4.5.1. CoordinatorAgent

Tác tử điều phối tạo kế hoạch gồm loại tác vụ, quan hệ phụ thuộc, công cụ và giới hạn thực thi. Kế hoạch được xây dựng bằng logic có cấu trúc trên tập hành động cho phép. Sau khi thu thập đủ kết quả, tác tử sử dụng mô hình ngôn ngữ để soạn câu trả lời từ bằng chứng đã đánh số và quyết định học tập có cấu trúc.

### 4.5.2. MultimodalEvidenceAgent

Tác tử bằng chứng chọn bộ chuyển đổi và công cụ theo mục tiêu, thu thập kết quả rồi chuẩn hóa thông tin xuất xứ. Khi có yêu cầu truy hồi bổ sung, truy vấn tập trung vào những nhận định còn thiếu căn cứ. Mỗi lời gọi công cụ tiếp tục chịu kiểm soát quyền tại bộ chuyển đổi tương ứng.

### 4.5.3. LearningDecisionAgent

Tác tử quyết định học tập đọc hồ sơ, nhận diện nhu cầu cá nhân hóa và lựa chọn chẩn đoán hoặc xếp hạng hành động. Nhánh này được kích hoạt có điều kiện trong P2/P3 khi yêu cầu cần trạng thái người học. Đối với yêu cầu kết hợp học liệu và hồ sơ, lỗi thời gian ở nhánh cá nhân được ghi nhận riêng để giữ phần phân tích tài liệu hợp lệ. Với yêu cầu chỉ dựa vào hồ sơ, lỗi dữ liệu dẫn đến kết quả chưa đủ căn cứ.

### 4.5.4. CriticVerificationAgent

Critic kiểm các atomic item, hợp đồng citation và learning decision policy. Kết quả phải parse theo typed VerificationResult; một verdict supported không có Evidence ID hợp lệ vẫn không đủ để phát hành. Nội dung khuyến nghị được gắn nhãn không thay cho một factual claim cần bằng chứng.

:::table Vai trò quyết định và giới hạn của các thành phần
| Thành phần | Quyết định trong quy trình | Phạm vi thực hiện |
|---|---|---|
| Coordinator | Lập kế hoạch, soạn và sửa câu trả lời | Tập hành động được đăng ký và cấp quyền |
| Evidence | Chọn công cụ/kênh, hợp nhất bằng chứng | Cung cấp dữ liệu cho bước sinh và kiểm chứng |
| Learning Decision | Chẩn đoán hoặc xếp hạng hành động | Quan sát đủ độ tin cậy và đúng chủ đề |
| Critic | Chấp nhận, sửa, truy hồi thêm hoặc từ chối | Nhận định, trích dẫn và chính sách quyết định |
| OCR/ASR/embedding/rerank/TTS | Xử lý chuyên biệt theo hợp đồng | Công cụ và dịch vụ được tác tử sử dụng |

![Các lớp tác tử và hợp đồng dữ liệu trong bộ điều phối](assets/agent_classes.png)

## 4.6. Typed DAG, scheduler và ngân sách

P0 kết hợp tác tử điều phối và bằng chứng với kiểm tra trích dẫn; P1 bổ sung Critic; P2 bổ sung quyết định học tập khi cần. P3 là bộ thực thi mặc định của nhánh đa tác tử, gồm đăng ký năng lực, kế hoạch có kiểu, lập lịch theo phụ thuộc và phục hồi có giới hạn. Bốn cấu hình này phục vụ khảo sát tác động của từng cơ chế trong kiến trúc đề xuất.

PlanValidator kiểm khóa step duy nhất, dependency tồn tại, chu trình, capability, tool được phép, risk, timeout và độ rộng song song. DagScheduler sử dụng các level đã xác thực; chỉ claim task khi các dependency đã hoàn tất. Khi có learner độc lập, Evidence và Learner có thể chạy song song; Draft đợi cả hai nhánh hợp lệ; Critic chỉ chạy sau Draft.

![P3: xác thực kế hoạch và thu thập bằng chứng theo dependency](assets/p3_plan.png)

Ngân sách được tổng hợp từ cấu hình hệ thống và tham số yêu cầu trong miền hợp lệ. Cấu hình mặc định cho phép 8 bước, 1 lần lập lại kế hoạch, 4 lần gọi công cụ, 32.000 token đầu vào, 10.000 token đầu ra và thời hạn 240 giây. Ngân sách áp dụng cho từng lượt chạy được lưu cùng thông tin thực thi để theo dõi mức tiêu thụ.

Mỗi lần draft, verify hoặc tool cần trừ vào ngân sách chung. Có tool timeout, deadline toàn run và giới hạn retry. Tối ưu chạy song song chỉ áp dụng ở bước độc lập; không chạy Critic song song với một draft chưa hoàn tất rồi dùng verdict cũ cho nội dung mới.

## 4.7. Kiểm chứng và phát hành câu trả lời từng phần

Quy trình đánh số bằng chứng trước khi sinh bản nháp. Critic phân loại nhận định, kiểm nguồn và lựa chọn hành động tiếp theo. Với retrieve_more, tác tử thu thập bổ sung nguồn tập trung; với revise, tác tử điều phối sửa nội dung bằng bằng chứng hiện có. Bản nháp sau sửa được kiểm lại trong ngân sách còn lại. Khi hết ngân sách, hệ thống chuyển sang phát hành phần hợp lệ hoặc từ chối có phạm vi.

Một partial answer chỉ hợp lệ nếu các factual claim còn phát hành đều có căn cứ, citation khớp claim và cấu trúc câu trả lời không bị cắt hỏng. Hàng bảng không đủ bằng chứng được xử lý theo policy; không flatten một bảng cắt dở thành văn xuôi rồi coi là đầy đủ. Những phần không thể xác định cần được nói cụ thể: thiếu dữ liệu learner, thiếu nguồn thứ hai hoặc chưa có locator yêu cầu.

Nếu lần verification đầu tiên lỗi provider/parser, hệ thống fail-closed. Khi đã có một phần an toàn và lần tái kiểm sau lỗi kỹ thuật, workflow có cơ chế khôi phục đúng draft/evidence/verdict an toàn gần nhất trong điều kiện cho phép; không tùy tiện tái sử dụng verdict cho câu trả lời khác. Controlled refusal khác failed: một bên là không thể kết luận trong policy, bên kia là lỗi thực thi.

![Kiểm chứng claim, sửa có giới hạn và phát hành full/partial/refusal](../../uml/report/figures/report_09_verification.png)

## 4.8. Thuật toán quyết định học tập cá nhân

### 4.8.1. Nguồn quan sát và làm trơn hồ sơ

LearnerProfileService tổng hợp mastery và observation chuẩn hóa, đồng thời hỗ trợ dữ liệu quiz/flashcard cũ trong phạm vi người dùng và workspace. Những nguồn đã được chuẩn hóa chỉ được tính một lần. Quan sát quiz mới lưu đáp án và điểm máy chủ; flashcard giữ loại tín hiệu tự đánh giá để phân biệt xuất xứ.

Với n quan sát có điểm trung bình chuẩn hóa s̄, ước lượng làm trơn được tính như sau:

:::equation m = (n × s̄ + 1) / (n + 2)

Công thức sử dụng tiên nghiệm Beta(1,1), làm giảm ảnh hưởng của số quan sát ít. Giá trị này biểu diễn ước lượng trạng thái học từ điểm đã có; mức tin cậy và nguồn quan sát được giữ riêng để giải thích quyết định.

### 4.8.2. Điều kiện cá nhân hóa và xếp hạng

Ranker v11 yêu cầu ít nhất hai quan sát có nguồn, độ tin cậy của khái niệm liên quan và toàn hồ sơ từ 0,4, đồng thời chủ đề phù hợp với mục tiêu. Khi chưa đạt điều kiện, hệ thống chuyển sang diagnostic v9. Các ngưỡng được cấu hình theo chính sách hiện hành và tiếp tục được đánh giá trong quá trình thực nghiệm.

Trong các khái niệm hợp lệ, độ ưu tiên được tính theo công thức:

:::equation priority(c) = min(1, 0,65 × (1 − mastery_c) + 0,20 × (1 − confidence_c) + 0,15 × due_c)

due_c bằng 1 nếu đến hạn ôn, ngược lại bằng 0. Hành động ưu tiên review_flashcards khi đến hạn; nếu chưa đến hạn, mastery dưới 0,55 chọn review_concept, còn lại practice_quiz. Khó khăn được chia foundation/standard/advanced theo ngưỡng source. Khi người dùng yêu cầu rõ study plan, action kế hoạch được tạo với approval_required.

Thời lượng được chọn theo giới hạn nhỏ nhất giữa yêu cầu và mục tiêu, trong miền cho phép. Độ tin cậy quyết định kết hợp thông tin từ hồ sơ và khái niệm; lợi ích kỳ vọng được tính bằng hàm cấu hình. Các đại lượng này là chỉ số kinh nghiệm phục vụ xếp hạng và giải thích hành động.

### 4.8.3. Provenance của quyết định và phê duyệt

![Vòng lặp từ quan sát học tập đến chẩn đoán hoặc quyết định được kiểm chứng](assets/learner_decision.png)

Định danh quiz và observation được giữ trong thông tin xuất xứ; danh sách evidence_ids của hành động tham chiếu các bằng chứng thuộc lượt chạy. Khi hợp nhất hoặc truy hồi bổ sung, bằng chứng cho quyết định được duy trì cùng bằng chứng học liệu. Critic kiểm tra các liên kết trước khi công bố đề xuất.

Sau khi kết quả vượt qua kiểm chứng, hệ thống lưu đồng bộ quyết định, đề xuất và yêu cầu phê duyệt. Chủ lượt chạy chấp thuận để tạo Study Job bằng khóa chống lặp; từ chối giữ nguyên trạng thái không tạo tác vụ. Trạng thái phê duyệt và tiến độ thực hiện kế hoạch được quản lý tách biệt.

## 4.9. Bộ nhớ được xác nhận và phân biệt với learner state

Rolling summary giữ mạch hội thoại; Memori lưu fact, preferences và graph cá nhân. Extraction nền chỉ tạo pending fact, không đưa ứng viên chưa duyệt vào recall hoặc graph dùng cho sản phẩm. Khi người dùng chấp thuận mới tạo fact và enrichment. Sửa/xóa phải làm mất hiệu lực cache, kể cả conversation chung do người khác tạo.

Learner state được tạo từ quan sát đánh giá có nguồn; Memori có thể cung cấp mục tiêu/tùy chọn đã xác nhận nhưng không được tự thay một bài kiểm tra. Chat thống nhất kết hợp ngữ cảnh cá nhân với học liệu theo phạm vi của người gửi; lịch sử và bộ nhớ không tự trở thành bằng chứng đánh giá năng lực. Thiết kế này tránh đánh đồng “tôi nghĩ mình yếu toán” với một kết quả đo năng lực.

![Bộ nhớ cá nhân: duyệt ứng viên, recall và đồng bộ graph](../../uml/report/figures/report_17_memory.png)

### 4.9.1. Các lớp ngữ cảnh và loại bộ nhớ

:::table Phân biệt các lớp ngữ cảnh của người sử dụng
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

![Trích xuất, duyệt và làm giàu fact cá nhân từ hội thoại](assets/memori_lifecycle_detail.png)

### 4.9.3. Truy hồi và xếp hạng fact cá nhân

MemoriRecall lấy các fact thuộc đúng entity/workspace có embedding và loại bộ nhớ phù hợp. Câu hỏi được mã hóa bằng embedding tương thích. Các vector được chuẩn hóa và tìm bằng FAISS IndexFlatIP; khi không có FAISS có đường NumPy cosine dự phòng. Đây là tìm kiếm trong tập fact đã lọc của chủ thể, khác với pgvector/FTS tìm học liệu toàn workspace.

Các ứng viên được bổ sung điểm trùng từ vựng để phân biệt câu gần nghĩa nhưng khác từ khóa. Tầng tìm kiếm sử dụng công thức nền sau khi có cả hai tín hiệu:

:::equation S_memory = 0,85 × cosine + 0,15 × lexical_overlap

S_memory được điều chỉnh bằng độ cũ, lần truy cập gần, độ trùng ngữ cảnh và importance. Ở cấu hình mặc định của bộ recall, fact quá 30 ngày chịu hệ số 0,5 mũ tuổi/30; fact được truy cập trong bảy ngày có thể tăng 1,2 lần. Hệ số ngữ cảnh tăng theo tỷ lệ token trùng và importance bổ sung trọng số trong khoảng do công thức quy định. Các hệ số dùng để ưu tiên, không kiểm chứng một fact là đúng hay thay sự chấp thuận của người dùng.

Mặc định lớp cấu hình cho phép xét tối đa 1.000 embedding và trả tối đa năm fact, với ngưỡng cosine tối thiểu 0,1; caller có thể thay đổi. Recall lấy rộng hơn để xếp lại rồi cắt limit và lọc similarity. Ngưỡng 0,1 của bộ nhớ khác ngưỡng relevance 0,30 của nguồn Chat. Một fact được xếp hạng cao không trở thành citation tài liệu nếu không có quan hệ nguồn canonical tương ứng.

### 4.9.4. Quan hệ đồ thị, notebook và thay đổi bộ nhớ

Memori tổ chức quan hệ dưới dạng bộ ba chủ thể–quan hệ–đối tượng và liên kết fact làm bằng chứng. Các bảng memori_knowledge_graph và memori_fact_graph_links giữ cấu trúc và truy nguyên của đồ thị bộ nhớ; các dịch vụ đồ thị hoặc tùy chọn Neo4j liên quan tuân theo cấu hình triển khai. Đây là đồ thị cá nhân, khác đồ thị học liệu LightRAG của workspace tại Mục 4.2.6. Hai lớp cùng có khái niệm thực thể/quan hệ nhưng không được trộn scope hoặc giả định tất cả đều nằm trong một kho duy nhất.

Graph search bộ nhớ có các đường vector, tìm triplet, duyệt quan hệ và kết hợp. Trong Chat, entity/workspace được truyền tường minh để giới hạn chủ thể. Việc duyệt graph bổ sung mối liên hệ từ dữ kiện đã được quản lý, không tạo quyền đọc fact của thành viên khác. Khi sửa hoặc xóa fact, liên kết bằng chứng graph cần được cập nhật hoặc gỡ; cache không được tiếp tục phản hồi nội dung cũ như thể fact còn hiệu lực.

Notebook là ghi chú được người dùng giữ lại từ thao tác trực tiếp hoặc sản phẩm học tập, được phân biệt bằng memory_type và source_type. Nội dung notebook không tự động chứng minh người học đã hiểu một khái niệm. Các quan sát chấm điểm và điều kiện confidence vẫn do learner service quản lý, dù một mục tiêu trong notebook có thể bổ sung ngữ cảnh cho đề xuất.

### 4.9.5. Bộ đệm và chính sách bộ nhớ trong Chat thống nhất

Cache ngữ cảnh dùng định danh người dùng, hội thoại và hash truy vấn phù hợp; bundle gồm memory, Memori và graph được lưu như một giá trị thống nhất, kể cả trường cố ý rỗng. TTL mặc định bundle là 600 giây; các khóa Memori riêng có thể là 900 giây. TTL giới hạn độ cũ nhưng không thay invalidation khi người dùng sửa hoặc xóa.

Đường invalidation tìm hội thoại trong workspace mà người dùng tạo hoặc đã gửi message, cộng cuộc hội thoại liên quan trực tiếp. Vì vậy, bộ nhớ cá nhân dùng trong conversation do người khác tạo cũng thuộc phạm vi làm mới. Recall cache miss có thể chạy các nhánh độc lập bằng session ngắn hạn; quá hạn hoặc hủy phải thu hồi tác vụ và kết nối. Nếu cache lỗi, đường đọc giảm cấp theo chính sách thay vì coi nội dung cache là nguồn dữ liệu gốc.

:::table Vai trò bộ nhớ trong Chat thống nhất
| Thành phần | Ngữ cảnh được sử dụng | Ranh giới bằng chứng |
|---|---|---|
| Lịch sử và summary | Giữ mạch trao đổi, giải tham chiếu trong câu hỏi | Không xem câu trả lời cũ là bằng chứng mới |
| Approved Memori và graph cá nhân | Mục tiêu, tùy chọn và dữ kiện đã được người dùng xác nhận | Đúng user/workspace; không suy đoán mastery từ lời tự kể |
| Học liệu và learner state | Bổ sung bằng chứng cho câu hỏi và quyết định có liên quan | Giữ xuất xứ, locator, observation và độ tin cậy tương ứng |
| Edit/reprocess | Lịch sử trước USER đang sửa; bỏ ngữ cảnh từ nhánh tương lai cũ | Không đưa summary hoặc memory suy ra từ nhánh bị thay vào kết quả mới |

Ví dụ, người dùng cho biết muốn học mỗi tối 30 phút và ưu tiên ví dụ Python. Hệ thống có thể đề xuất hai ứng viên cần duyệt; sau khi duyệt, các fact hỗ trợ cách trình bày và ràng buộc thời gian cho câu hỏi sau. Chúng không đủ để kết luận người dùng yếu hồi quy tuyến tính. Kết luận về điểm yếu cần các quan sát học tập có nguồn và điều kiện confidence của LearningDecisionAgent.

![Recall bộ nhớ cá nhân, xếp hạng và quản lý cache trong Chat thống nhất](assets/memori_recall_detail.png)

## 4.10. Tính nguyên tử, outbox và recovery

Finalizer lưu thông điệp trả lời, trích dẫn, quyết định, phê duyệt, liên kết thông điệp kết quả và trạng thái kết thúc trong cùng giao dịch áp dụng. Sự kiện kết thúc phản ánh kết quả đã commit. Outbox quản lý thứ tự sự kiện theo lượt chạy, kết hợp thử lại và trạng thái dead-letter khi không thể phát thành công.

Send streaming, buffered Send và Edit dùng chung advisory lock theo conversation. Trong Edit, lịch sử được cắt trước USER đích; mọi nhánh cache/guardrail/sanitizer phải giữ semantics staging. Chỉ khi đủ điều kiện thành công mới cập nhật USER, xóa nhánh snapshot và công bố assistant mới. Study side effect cũng stage cùng transaction rồi dispatch sau commit.

![Trình tự Chat P3 và ranh giới commit kết quả](../../uml/report/figures/report_23_sequence_chat.png)

Lượt P3 không phải Edit bị gián đoạn được đưa về resume_queued. Worker giành quyền xử lý bằng phép cập nhật có điều kiện và token sở hữu. Điểm khôi phục result_ready cho phép hoàn tất kết quả đã chuẩn bị; các giai đoạn sớm hơn được chạy lại với định danh chống lặp. Lượt Edit bị gián đoạn giữ nhánh hội thoại cũ. Lần thực thi ban đầu nằm trong vòng đời yêu cầu; worker phục hồi tiếp tục theo bước thay vì giữa dòng token.

![Thay thế nhánh hội thoại khi chỉnh sửa câu hỏi](../../uml/report/figures/report_07_edit.png)

![Phục hồi lượt chạy P3 bằng quyền giữ xử lý và điểm khôi phục](../../uml/report/figures/report_10_recovery.png)

![Vòng đời lượt chạy Agent và quan hệ với phê duyệt](assets/agent_states.png)

## 4.11. Phân tuyến thực thi và lựa chọn mô hình tự động

Hệ thống có hai tầng lựa chọn tự động. Tầng phân tuyến thực thi chọn Fast, RAG hoặc Multi-Agent theo yêu cầu xử lý. Tầng lựa chọn mô hình xác định nguồn cung cấp và mô hình sinh nội dung. Bộ quản lý thử các nhà cung cấp theo thứ tự khả dụng; riêng CloudCode xếp hạng ứng viên theo loại tác vụ, nhóm năng lực, độ trễ và độ tin cậy.

Trước khi gọi, bộ chọn lọc ứng viên theo quyền, hạn mức, cửa sổ ngữ cảnh và tính năng. Quyền sử dụng mô hình được theo dõi riêng với tính hợp lệ của khóa. Khi chọn thủ công, Chat giữ đúng ánh xạ mô hình; việc chuyển tài khoản chỉ áp dụng cho cùng mô hình theo chính sách. Chuyển mô hình dự phòng chỉ diễn ra trước token nội dung đầu tiên.

Đối với sinh nội dung văn bản trong Study, mô hình được chọn thủ công được thử trước. Khi lỗi được nhận diện là hết hạn mức, giới hạn tốc độ hoặc mô hình không còn được hỗ trợ, dịch vụ cho phép một lần gọi lại qua Auto và ghi nhận mô hình thực tế đã sử dụng. Những lỗi khác được chuyển về trạng thái thất bại, không tự động đổi mô hình theo ngoại lệ này. Chính sách Study văn bản không thay đổi quy tắc giữ nguyên mô hình của Chat thủ công hoặc của tác vụ tạo ảnh chọn thủ công.

Độ phù hợp của ứng viên CloudCode được khởi tạo theo nhóm năng lực và tác vụ. Thành phần tốc độ sử dụng độ trễ trung bình của các lượt gọi thành công; thành phần chi phí hiện có giá trị chung cho các ứng viên CloudCode. Vì vậy, bộ chọn hiện tối ưu theo thông tin vận hành và cấu hình năng lực, chưa phải mô hình dự đoán chất lượng đã được huấn luyện. Các thí nghiệm so sánh sử dụng mô hình cố định.

![Lựa chọn mô hình thủ công, tự động và dự phòng](../../uml/report/figures/report_06_model_router.png)

## 4.12. Đặc điểm phương pháp và giới hạn nội tại

Phương pháp đề xuất kết hợp evidence contract, selective orchestration, kiểm chứng và decision policy trong cùng một đường kiểm soát. Điểm mạnh kỹ thuật là truy vết và giới hạn hành động. Giới hạn nội tại là dependency vào chất lượng retrieval, verdict của model kiểm chứng và chất lượng quan sát learner. Một vòng kiểm tra thứ hai không thể tự tạo bằng chứng mà corpus không có.

Ở giai đoạn giữa kỳ, kiến trúc tạo cơ sở tích hợp và quan sát các thành phần nghiên cứu. Chương 6 đánh giá những thành phần đã có dữ liệu thực nghiệm; kế hoạch mở rộng đối sánh và đánh giá người học được trình bày trong Chương 7.

## 4.13. Thiết kế cơ sở dữ liệu

### 4.13.1. Tổ chức lược đồ và quy ước quan hệ

Cơ sở dữ liệu quan hệ gồm 57 bảng với 655 thuộc tính thuộc mười miền nghiệp vụ và 105 ràng buộc khóa ngoại. Khóa chính định danh bản ghi; khóa ngoại liên kết tài nguyên và trạng thái xử lý. Ràng buộc duy nhất bảo vệ các quan hệ một–một hoặc khóa chống lặp. Thuộc tính cho phép NULL thể hiện thông tin tùy chọn, quan hệ chưa hình thành hoặc trạng thái chưa kết thúc.

Các sơ đồ theo miền thể hiện khóa chính và khóa ngoại; bảng từ điển đi kèm trình bày toàn bộ thuộc tính, kiểu dữ liệu và tính bắt buộc. Quan hệ giữa hai miền được mô tả tại bảng liên kết tương ứng. Với khóa ngoại không duy nhất, một bản ghi cha có thể gắn với nhiều bản ghi con; khóa ngoại duy nhất giới hạn tối đa một bản ghi con. Khóa ngoại tùy chọn cho phép bản ghi con chưa gắn với bản ghi cha.

### 4.13.2. Các chuỗi quan hệ nghiệp vụ chủ đạo

Chuỗi học liệu bắt đầu từ workspace, danh mục và tài liệu. Mỗi tài liệu có các phiên bản; mỗi phiên bản cung cấp những đoạn trích làm đơn vị truy hồi. Tài sản ảnh hoặc bảng được gắn với phiên bản và đoạn trích neo. Embedding văn bản và embedding tài sản được lưu ở các bảng riêng, trong khi capability phản ánh mức sẵn sàng của từng kênh chỉ mục.

Chuỗi hội thoại bắt đầu từ conversation và các message. Citation liên kết thông điệp trả lời với chunk. Agent Run gắn với người dùng, workspace và các thông điệp yêu cầu/kết quả; bên dưới là step, tool call, evidence và decision. HumanApproval biểu diễn trạng thái đồng ý cho hành động, còn WorkflowOutbox lưu sự kiện cần phát sau giao dịch.

Chuỗi cá nhân hóa liên kết learning concept, mastery, observation và goal với người học. Observation lưu tín hiệu có nguồn; recommendation gắn đề xuất với quá trình ra quyết định. Trong Xưởng học tập, Job quản lý tiến trình tạo nội dung, còn quiz, flashcard và artifact lưu các dạng sản phẩm. Bộ nhớ cá nhân tách fact chờ duyệt, fact được sử dụng và liên kết đồ thị để duy trì xuất xứ của thông tin.

![Quan hệ liên miền từ học liệu đến bằng chứng và quyết định học tập](assets/data_relationships.png)

:::schema

### 4.13.13. Ràng buộc toàn vẹn và vòng đời dữ liệu

Các thao tác xóa được thực hiện theo chính sách của từng quan hệ. CASCADE áp dụng cho bản ghi phụ thuộc có cùng vòng đời; SET NULL giữ bản ghi lịch sử khi đối tượng tham chiếu được loại bỏ; quan hệ không chỉ định hành động xóa sử dụng kiểm soát tham chiếu của cơ sở dữ liệu. Các bảng quan hệ nhiều–nhiều sử dụng khóa ghép hoặc ràng buộc duy nhất phù hợp.

Thông tin trong JSONB và ARRAY phục vụ kế hoạch, nguồn gốc, danh sách bằng chứng và cấu hình linh hoạt. Những tham chiếu này được kiểm tra tại tầng dịch vụ, độc lập với các ràng buộc khóa ngoại SQL. Bốn bảng pattern_feedback, pattern_metrics, routing_adjustments và meta_pattern_usage thuộc phần lược đồ chuẩn bị cho thống kê pattern; đường lưu trữ runtime tương ứng chưa được tích hợp tại mốc giữa kỳ.

# CHƯƠNG 5. HIỆN THỰC VÀ GIAO DIỆN HỆ THỐNG

## 5.1. Công nghệ và tổ chức mã nguồn

Backend sử dụng Python/FastAPI, SQLAlchemy bất đồng bộ và schema Pydantic. Frontend sử dụng React, TypeScript và Vite; server state được quản lý bằng query cache, trong khi phiên đăng nhập, theme, locale và trạng thái hội thoại được tổ chức ở store/context tương ứng. PostgreSQL cùng pgvector giữ dữ liệu quan hệ và vector; Redis tách cache với broker; MinIO lưu object; Neo4j phục vụ graph. Celery chạy các nhóm worker OCR/chuyển đổi, index, enrichment, Study, Memori và Agent recovery.

Việc chia mô-đun theo miền tách đường xử lý yêu cầu khỏi tác vụ nền. API quản lý ranh giới truy cập, dịch vụ thực hiện nghiệp vụ, bộ chuyển đổi công cụ chuẩn hóa kết quả, còn lớp lưu trữ quản lý trạng thái quy trình. Các tác tử sử dụng những thành phần này thông qua hợp đồng có kiểu.

:::table Ánh xạ thành phần vào source
| Thành phần | Vị trí | Trách nhiệm |
|---|---|---|
| Chat API/pipeline | api/v1/chat.py; services/conversation/chat_pipeline.py | Auth, scope, Send/Edit, phân tuyến và SSE |
| Bốn Agent | services/agents/ | Plan, evidence, learner action và verification |
| Runtime Agent | services/agentic/ | Contract, registry, scheduler, budget, persistence, finalizer |
| Truy hồi đa phương thức | services/search/; documents/multimodal_index_service.py | Kênh retrieval, asset và vector |
| Hồ sơ người học | services/learner/ | Observation, mastery, profile và ranker |
| Tác vụ học tập | services/study/; queue/tasks/study.py | Job, generation, review, media và export |
| Bộ nhớ | services/memori/; queue/tasks/memori_tasks.py | Pending approval, fact và graph |
| Đánh giá | server/evaluation/ | Dataset manifest, runner, prediction và metrics |

:::table Các hợp đồng phiên bản tại mốc đối chiếu 02/11/2026
| Thành phần | Phiên bản | Vai trò |
|---|---|---|
| P0/P1 | evidence-critic-p1:v6 | Biến thể không/có Critic |
| P2 | autonomous-learning-p2:v6 | Bổ sung learner decision có điều kiện |
| P3 | supervisor-dag-p3:v14 | Typed DAG và recovery có giới hạn |
| Critic | critic-verification:v9 | Kiểm từng claim và decision policy |
| Ranker / diagnostic | learning-decision-ranker:v11 / learning-gap-diagnostic:v9 | Xếp hạng hoặc chẩn đoán theo độ tin cậy |
| Study | study-artifact-v13 / original-source-review:v8 | Sinh và kiểm nguồn nội dung học |
| Storyboard | lesson-visual-plan:v14 | Kế hoạch cảnh theo nhãn nguồn do máy chủ quản lý; kiểm coverage và giới hạn batch |
| Chat / Complexity Router | policy:v12-unified-chat / complexity-router:v3 | Một luồng kết hợp; cấm field chọn chế độ nguồn đã bỏ |

Mã phiên bản được lưu cùng cấu hình và kết quả thực thi để xác định chính sách xử lý tại thời điểm đánh giá. Chương 6 trình bày phiên bản tương ứng với từng nhóm thực nghiệm.

![Xác thực, quản lý phiên và phân quyền tài nguyên](../../uml/report/figures/report_18_identity.png)

## 5.2. Triển khai và môi trường thực thi

Docker Compose kết nối frontend, backend, worker và các dịch vụ lưu trữ trong mạng nội bộ. Các hàng đợi tách biệt giảm ảnh hưởng của OCR/ASR đến Study và phục hồi tác vụ. Mô hình cục bộ được lưu đệm để hạn chế tải lại khi worker khởi động. FFmpeg được cung cấp trong container xử lý media để mã hóa, ghép và kiểm tra tệp âm thanh, video.

![Sơ đồ triển khai theo các dịch vụ Docker Compose](../../uml/report/figures/report_22_deployment.png)

Trong môi trường phát triển, mã nguồn được liên kết vào container để hỗ trợ cập nhật. Môi trường bàn giao sử dụng ảnh container theo phiên bản, kết hợp định danh mã nguồn và cấu hình kiểm thử. Khóa bí mật được tách khỏi nội dung công bố. Đánh giá tải, phục hồi và an toàn thư viện tiếp tục được thực hiện trước khi mở rộng triển khai công khai.

### 5.2.1. Quản lý dữ liệu, sao lưu và phục hồi

PostgreSQL quản lý trạng thái nghiệp vụ và tham chiếu tài nguyên; MinIO giữ tệp và tài sản; Neo4j cung cấp chỉ mục đồ thị; Redis broker duy trì hàng đợi độc lập với cache. Phương án phục hồi cần giữ tính tương ứng giữa phiên bản dữ liệu quan hệ, đối tượng và chỉ mục được công bố. Migration được quản lý bằng Alembic; việc nâng cấp và quay lui được kiểm tra trên cơ sở dữ liệu thử.

Giai đoạn hoàn thiện bố trí kiểm tra khôi phục từ bản sao lưu bằng các thao tác đọc nguồn, truy hồi và mở sản phẩm học tập. Đánh giá gián đoạn phân biệt mất cache với mất broker, lỗi lưu trữ với lỗi mô hình, đồng thời theo dõi quyền giữ xử lý, tác vụ lặp và trạng thái sau phục hồi. Hiện chưa có số đo dài hạn đủ để kết luận mức sẵn sàng vận hành quy mô lớn.

### 5.2.2. Luồng dữ liệu và quyền riêng tư

Khi gọi mô hình ngoài, nội dung gửi đi phụ thuộc tác vụ: câu hỏi và lịch sử trong phạm vi, đoạn trích được chọn, ảnh phục vụ suy luận thị giác hoặc kịch bản phục vụ TTS. Thông tin xác thực được dùng tại lớp kết nối, tách khỏi nội dung sinh. Quan sát học tập, bộ nhớ và quyền truy cập mô hình được xử lý theo người dùng hiện hành, kể cả khi hội thoại thuộc workspace dùng chung.

Xóa một bản ghi nghiệp vụ cần đồng bộ tài nguyên liên quan và cache theo chính sách vòng đời. Các URL ký trước có thời hạn sử dụng riêng. Cơ chế xuất toàn bộ dữ liệu cá nhân, thiết lập retention tập trung và nghiên cứu với người học là những hạng mục tiếp tục được xác định trong giai đoạn hoàn thiện; phạm vi hiện tại không đồng nhất với một hệ thống quản trị dữ liệu cá nhân đầy đủ.

## 5.3. Hiện thực kho học liệu và nguồn đa phương thức

Kho học liệu cung cấp upload, nhập URL, danh mục, trạng thái xử lý và xem nguồn. Người dùng nhìn thấy trạng thái tài liệu theo tiến trình, không phải chờ một request HTTP dài kết thúc toàn bộ OCR/index. Bản xem bảng tính giữ cấu trúc hàng/cột để người học có thể đối chiếu giá trị, thay vì hiển thị chuỗi text lệch hàng.

Đường tải lên bằng URL ký trước xác nhận kích thước và mã kiểm tra toàn vẹn trước khi đưa vào hàng đợi. Dữ liệu capability được nạp trước khi tạo phản hồi trong phiên cơ sở dữ liệu bất đồng bộ. Quy trình lập lại chỉ mục giữ định danh phiên bản và neo trích dẫn; dữ liệu trích xuất được chuẩn hóa đối với các trường tùy chọn trước khi xử lý tiếp.

![Trình tự upload và hai nhánh index/enrichment](../../uml/report/figures/report_24_sequence_upload.png)

![Trạng thái tài liệu trong quá trình tiếp nhận và lập chỉ mục](../../uml/report/figures/report_25_document_states.png)

![Kho học liệu ở trạng thái chưa có tài liệu trên tài khoản kiểm thử](../../../server/evaluation/results/full_flow_55/20261025_campaign_128_views/desktop_vi_light_knowledge.png)

Giao diện kho tách danh mục, vùng tìm kiếm, trạng thái hoạt động/lưu trữ và thao tác thêm học liệu. Trạng thái rỗng được hiển thị rõ, trong khi tiến trình xử lý và khả năng xem nguồn được cập nhật theo dữ liệu máy chủ. Ảnh minh họa thể hiện bố cục trước khi nhập nguồn.

## 5.4. Hiện thực Chat, trích dẫn và dấu vết Agent

Giao diện Chat cho phép chọn workspace, nguồn và mô hình trong một luồng kết hợp học liệu với AI, không yêu cầu chọn chế độ nguồn riêng. Nội dung trả lời được tách khỏi bảng tiến trình tác tử. Các bước được hiển thị theo hành động nghiệp vụ như thu thập bằng chứng, soạn câu trả lời và kiểm chứng. Giao diện tập trung vào kết quả, nguồn và trạng thái xử lý.

Citation gắn với nguồn thực được answer sử dụng. UI ánh xạ lại số hiển thị theo danh tính chunk và thứ tự xuất hiện mà không làm đổi nguồn gốc. Reload tải message/trace đã lưu để phản ánh trạng thái server, không nối thêm một response lỗi vào nhánh cũ của Edit. Trạng thái hoàn tất, chưa đủ bằng chứng và thất bại cần nhất quán giữa SSE và dữ liệu persisted.

![Chat có trích dẫn tại lượt kiểm ngày 26/10, trước khi hợp nhất giao diện](../../../server/evaluation/results/final_verification_campaign/20261026_chat_width_regression_v1/desktop_vi_light_sources.png)

![Giao diện Chat thống nhất ngày 02/11 trên tài khoản kiểm thử mô phỏng](../../../server/evaluation/results/unified_chat_20261102/browser_v4/vi_desktop.png)

Giao diện sau cập nhật giữ bộ chọn nguồn và mô hình, loại bỏ bộ chọn ba chế độ nguồn. Hình ngày 02/11 sử dụng tài khoản và dữ liệu phản hồi mô phỏng để kiểm tra bố cục cùng hợp đồng gửi yêu cầu; không đại diện cho lượt sinh nội dung mới bằng mô hình thật. Hình có trích dẫn ngày 26/10 được giữ để minh họa khả năng đối chiếu nguồn ở thời điểm kiểm thử tương ứng.

Khi chọn trích dẫn, giao diện mở nội dung nguồn và thông tin vị trí để hỗ trợ đối chiếu. Danh sách hội thoại, nội dung trao đổi và bộ nhớ được tách thành các vùng; trên màn hình hẹp, các vùng phụ được chuyển sang ngăn mở theo nhu cầu để giữ diện tích đọc câu trả lời.

![Giao diện đề xuất học tiếp trên hồ sơ người học mô phỏng](../../../server/evaluation/results/final_verification_campaign/20261026_learning_chat_browser_v2/desktop_vi_dark.png)

Giao diện minh họa đề xuất bài chẩn đoán trong giới hạn năm phút và trạng thái đã lưu của lượt chạy. Dữ liệu kiểm thử được xây dựng để quan sát cách hệ thống phản hồi khi hồ sơ chưa đáp ứng điều kiện cá nhân hóa.

## 5.5. Hiện thực Study và vòng lặp luyện tập

Xưởng học tập hiện khai báo 16 loại chuyển đổi. Các action dùng chung lifecycle durable Job nhưng có hợp đồng đầu ra riêng. Quiz và flashcard được lưu thành cấu trúc tương tác; các artifact khác có cấu trúc nội dung, nguồn và metadata phục vụ viewer/export. Các yêu cầu so sánh nguồn phải có ít nhất hai tài liệu phân biệt, đọc được và thuộc scope.

:::table Các loại sản phẩm Study
| Nhóm | Loại sản phẩm | Đặc điểm sử dụng |
|---|---|---|
| Tổng hợp kiến thức | summary, study_guide, key_concepts | Tóm tắt, sổ tay, bảng thuật ngữ/quy tắc |
| Luyện tập | faq, quiz, flashcards, mock_exam, case_study | Hỏi đáp, trắc nghiệm, ghi nhớ, đề mô phỏng, tình huống |
| Trực quan hóa/đọc sâu | mind_map, canvas_board, compare_sources, annotated_reading | Cây kiến thức, luồng, đối chiếu nguồn, chú thích |
| Lập kế hoạch/media | study_plan, audio_script, exam_outline, five_min_lesson | Kế hoạch, podcast, đề cương và video bài giảng |

Cơ chế đối chiếu nguồn gốc và kiểm tra cấu trúc được áp dụng trước khi lưu sản phẩm. Các bước kiểm tra bao gồm số liệu, trích dẫn, độ đầy đủ trường và cấu trúc nội dung. Đánh giá tự động hỗ trợ sàng lọc đầu ra; chất lượng sư phạm được đặt trong nhóm đánh giá độc lập ở giai đoạn tiếp theo.

![Giao diện đối chiếu hai nguồn học liệu](../../../server/evaluation/results/final_verification_campaign/20261026_generated_planning_views_v3/desktop_compare_sources.png)

![Quy trình tạo sản phẩm học tập và lưu kết quả](../../uml/report/figures/report_05_study.png)

![Vòng đời tác vụ tạo học liệu](../../uml/report/figures/report_27_study_states.png)

### 5.5.1. Quiz được máy chủ chấm

Client gửi danh sách đáp án theo thứ tự. Backend khóa và đọc lại bộ quiz, chấm theo đáp án lưu trữ rồi ghi bài làm với phiên bản server-quiz-grading:v1. Yêu cầu thiếu đáp án, chỉ số không hợp lệ hoặc tái sử dụng khóa chống lặp với nội dung khác bị từ chối. Gửi lại do lỗi mạng giữ nguyên khóa; bắt đầu lượt làm mới tạo khóa mới.

Điểm được lưu cùng observation để hồ sơ học tập có nguồn truy ngược. Chức năng hướng đến tự luyện và theo dõi tiến độ; người học có thể xem lời giải. Những bản ghi được tạo trước phiên bản chấm điểm máy chủ được phân biệt bằng nguồn và phiên bản xử lý.

![Chuỗi luyện tập, chấm điểm và ghi nhận quan sát học tập](../../uml/report/figures/report_13_practice.png)

![Giao diện làm quiz với các lựa chọn độc lập](../../../server/evaluation/results/final_verification_campaign/20261026_generated_task_views_initial_v1/desktop_quiz.png)

![Giao diện ôn flashcard và ghi nhận tự đánh giá](../../../server/evaluation/results/final_verification_campaign/20261026_generated_task_views_retry_v2/desktop_flashcards.png)

Quiz yêu cầu chọn đáp án và nộp để ghi kết quả, còn flashcard cung cấp thao tác lật thẻ và đánh dấu cần ôn hoặc đã nhớ. Hai kiểu tương tác tạo các loại quan sát khác nhau. Nội dung trong hình là sản phẩm của các lượt kiểm thử có nguồn; ảnh giao diện minh họa cơ chế sử dụng, không đại diện cho đánh giá sư phạm độc lập.

### 5.5.2. Media học tập

Video bài giảng dùng kịch bản, storyboard, ảnh minh họa, chữ/công thức ghép có kiểm soát, TTS và FFmpeg. Ảnh AI được kiểm trước khi composition; chữ hợp lệ ghép sau đó không bị cấm chỉ vì OCR thấy text. Storyboard v14 xử lý tối đa năm shot trong mỗi lượt gọi với giới hạn 5.000 token đầu ra. Máy chủ cung cấp các nhãn trích từ nguồn; mô hình lựa chọn bằng label_ids thay vì tự viết lại cụm từ nguồn. Mỗi batch có tối đa một lần sửa các shot thiếu hoặc không hợp lệ; các shot hợp lệ được giữ lại, sau đó toàn bộ kế hoạch được kiểm đủ coverage và không trùng trước khi công bố. Preview và bản xuất dùng chung ảnh đã composition để giảm khác biệt hình thức. Việc kế hoạch cảnh hợp lệ không đồng nghĩa đã tạo đủ ảnh hoặc xuất được MP4.

![Luồng media: tách kiểm ảnh, lời dẫn và bản xuất](../../uml/report/figures/report_14_media.png)

Quy trình media gồm các giai đoạn sinh kịch bản, tạo cảnh, tổng hợp âm thanh và xuất tệp. Từng giai đoạn có trạng thái riêng; thời lượng và đồng bộ âm thanh–hình ảnh được đo trên tệp xuất. Kết quả thực nghiệm theo phiên bản được trình bày tại Mục 6.8.

## 5.6. Bộ nhớ, cá nhân hóa và giao diện phê duyệt

Trang bộ nhớ cho phép xem fact, ứng viên chờ duyệt, preferences, attributes, notebook và graph. Người dùng có thể sửa/xóa nội dung; cache và quan hệ graph cần đồng bộ theo nguồn fact. Chỉ dữ kiện được duyệt mới được khai thác ở đường recall yêu cầu xác nhận. Tính năng này bổ sung ngữ cảnh, không tạo quyền xem dữ liệu cá nhân của người cùng workspace.

LearningDecisionCard hiển thị action, thời lượng, lý do và alternatives; với approval còn pending thì cung cấp thao tác chấp thuận/từ chối. Sau reload, UI tải trạng thái persisted và liên kết Job nếu có. Trình bày điểm theo thang heuristic cần tách với ngôn ngữ xác suất thành công để người dùng không hiểu sai mức chắc chắn.

![Trình chỉnh sửa sổ tay học tập trên dữ liệu mô phỏng](../../../server/evaluation/results/final_verification_campaign/20261025_notebook_after_v2/desktop_vi_light.png)

Sổ tay cung cấp vùng chỉnh sửa tập trung và thao tác lưu/hủy riêng. Nội dung nhập được quản lý độc lập với kết quả AI đang sinh. Khi lưu thành công, bản ghi có thể mở lại; các thay đổi chưa xác nhận không được trình bày như đã lưu trên máy chủ.

## 5.7. Cấu hình AI, thống kê và thao tác quản trị

Trang cấu hình AI quản lý nguồn BYOK và tài khoản CloudCode theo phạm vi quyền. Sau add/update/delete/test key hoặc account, các query danh sách model, trạng thái và thống kê cần được invalidate/revalidate. Catalog hiển thị tên/ID model và nguồn, đồng thời phân biệt tồn tại trong catalog, được account cung cấp và đã xác minh một lượt gọi.

Analytics tổng hợp lượt sử dụng, token và chi phí ước tính từ dữ liệu đã ghi. Giao diện tách trạng thái lỗi tải khỏi giá trị thống kê bằng không. Quản trị người dùng bảo vệ tài khoản ADMIN hoạt động cuối; thay đổi workspace và chuyển chủ sở hữu sử dụng khóa cùng bước kiểm quyền sau khi chờ. Các chức năng này hỗ trợ giám sát vận hành các quy trình nghiên cứu.

![Quản lý danh mục mô hình và trạng thái kết nối](../../uml/report/figures/report_15_catalog.png)

![Theo dõi hoạt động, thống kê và thông báo hệ thống](../../uml/report/figures/report_19_operations.png)

![Cấu hình AI trên tài khoản chưa liên kết nguồn mô hình](../../../server/evaluation/results/full_flow_55/20261025_campaign_128_views/desktop_vi_light_ai-config.png)

Ba vùng mô hình, tài khoản CloudCode và API key cá nhân thể hiện các lớp thông tin khác nhau. Trạng thái chưa cấu hình trong hình khác với khóa sai, hết hạn mức hoặc chưa xác minh lượt gọi. Thao tác cập nhật kết nối được phản ánh lại ở danh mục và trạng thái liên quan.

![Thống kê và luyện tập trên hồ sơ người học mô phỏng](../../../server/evaluation/results/final_verification_campaign/20261026_analytics_server_grading_v1/analytics-server-grade.png)

Trang phân tích kết hợp lịch sử hoạt động, kết quả quiz, tiến độ thẻ và vùng tiếp tục luyện tập. Số liệu trong hình thuộc tài khoản mô phỏng và dùng để kiểm tra hiển thị, không phải kết quả nghiên cứu hiệu quả học tập với người tham gia thật.

### 5.7.1. Điều hướng và trạng thái tương tác

Các trang nghiệp vụ gồm Dashboard, kho học liệu, Chat, Xưởng học tập, bộ nhớ, cấu hình AI, Analytics và Settings. Trang Users được bảo vệ theo vai trò quản trị. Giao diện hỗ trợ tiếng Việt/Anh và chế độ sáng/tối; trạng thái đang tải, rỗng, lỗi và dữ liệu đã lưu được phân biệt theo từng vùng. Các thao tác bất đồng bộ cập nhật đúng workspace và đối tượng đang mở để tránh phản hồi cũ ghi đè lựa chọn mới.

## 5.8. Kịch bản sử dụng tích hợp

:::table Kịch bản trình diễn bám ba trọng tâm
| Bước | Thao tác | Điều cần quan sát |
|---|---|---|
| 1 | Tạo/chọn workspace và tải PDF, ảnh, bảng | Quyền, version, capability và nguồn mở lại được |
| 2 | Hỏi một câu ngắn có đáp án trong nguồn | Đường RAG phù hợp, citation đúng đối tượng |
| 3 | Yêu cầu đối chiếu đa nguồn và giới hạn thiếu căn cứ | Plan, evidence, Critic và phần trả lời có kiểm chứng |
| 4 | Tạo quiz, làm và nộp đáp án | Điểm server, observation và retry không trùng |
| 5 | Hỏi nên học tiếp trong thời gian ngắn | Diagnostic/ranking theo độ tin cậy, đúng scope |
| 6 | Yêu cầu kế hoạch cần đồng ý | Approval pending, reject không tạo Job, approve idempotent |
| 7 | Reload và xem trace/nguồn | Kết quả persisted, event không lặp, trạng thái nhất quán |

Kịch bản kết nối ba trọng tâm nghiên cứu trong một hành trình sử dụng: khai thác học liệu, kiểm chứng nội dung và lựa chọn bước học tiếp. Các thao tác lưu, tải lại và phê duyệt giúp quan sát mối liên hệ giữa kết quả trên giao diện và trạng thái nghiệp vụ.

### 5.8.1. Trường hợp minh họa quyết định khi hồ sơ chưa đủ tin cậy

Trong lượt kiểm ngày 26/10, tài khoản người học mô phỏng hỏi bước học tiếp dựa trên kết quả quiz, với giới hạn năm phút. Hồ sơ có một khái niệm Alfa được ghi nhận một quan sát, mastery khoảng 0,67 và confidence 0,20; một hoạt động quiz khác có hai quan sát, mastery 0,50 và confidence 0,40. Nhánh học tập đọc đúng dữ liệu trong phạm vi tài khoản rồi chuyển các quan sát thành bằng chứng của lượt chạy.

:::table Diễn tiến của trường hợp đề xuất bài chẩn đoán
| Thành phần | Dữ liệu hoặc kết quả quan sát |
|---|---|
| Yêu cầu | Lựa chọn bước học tiếp từ tiến độ quiz, trong năm phút |
| Điều kiện hồ sơ | Khái niệm liên quan chỉ có một quan sát và confidence 0,20 |
| Điều phối | P3 v14 thực hiện thu thập, quyết định, soạn và kiểm chứng |
| Đầu ra | Đề xuất bài chẩn đoán ngắn, giữ giới hạn năm phút |
| Bằng chứng | Hai nguồn đánh giá người học được liên kết trong phản hồi |
| Trạng thái | Một thông điệp kết quả được lưu; một sự kiện kết thúc lượt chạy |
| Phê duyệt | Không tạo yêu cầu duyệt cho lời khuyên chỉ đọc |
| Tải lại | Thẻ quyết định giữ thời lượng và các điểm số trên bốn tổ hợp hiển thị |

Thời gian của lượt Chat là 67,362 giây, bao gồm xử lý quy trình và gọi mô hình; khác với thời gian riêng của thuật toán xếp hạng cục bộ. Trường hợp này minh họa phản ứng khi tín hiệu học còn yếu: hệ thống đề xuất chẩn đoán thay vì khẳng định một điểm yếu đã được xác định chắc chắn. Phạm vi minh họa là một lượt tư vấn và tải lại kết quả, chưa bao gồm hành động phê duyệt để tạo tác vụ dài hạn hoặc đánh giá tác động học tập.

## 5.9. Giao diện lập trình theo nhóm chức năng

Các API được tổ chức theo miền nghiệp vụ, gồm 238 thao tác HTTP trên 203 URL. Bảng mô tả phương thức, đường dẫn và chức năng của từng thao tác. Đường dẫn được tính từ địa chỉ gốc của dịch vụ backend. Các lược đồ OpenAPI quy định dữ liệu đầu vào, phản hồi và cấu trúc lỗi; quyền truy cập được áp dụng theo phiên, vai trò và tài nguyên.

:::apis

# CHƯƠNG 6. THỰC NGHIỆM, KIỂM THỬ VÀ ĐÁNH GIÁ GIỮA KỲ

## 6.1. Nguyên tắc đánh giá

Đánh giá được tổ chức ở ba cấp: kiểm thử kỹ thuật, đánh giá chất lượng thành phần và đánh giá toàn quy trình. Kiểm thử kỹ thuật xem xét quyền, giao dịch và trạng thái; đánh giá thành phần đo truy hồi, kiểm chứng và quyết định; đánh giá toàn quy trình xem xét khả năng hoàn thành yêu cầu học tập và chi phí xử lý. Hiệu quả học tập là nội dung cần nghiên cứu với người học ở giai đoạn tiếp theo.

Thực nghiệm được tổng hợp từ các đợt đánh giá ngày 23–26/10/2026 [S4]–[S7]. Mỗi đợt được phân biệt theo cấu hình, phiên bản và tập mẫu; lỗi nhà cung cấp và đầu ra không hợp lệ được thống kê cùng kết quả tương ứng.

## 6.2. Dữ liệu, cấu hình và khả năng tái lập

:::table Dữ liệu và mục tiêu đánh giá
| Nguồn | Quy mô sử dụng | Mục tiêu | Giới hạn |
|---|---|---|---|
| MultiModalQA | 140 câu dev, 20 câu mỗi nhóm; 1.266 ảnh | Candidate-scoped retrieval ảnh/bảng/text | Không phải QA toàn corpus hoặc held-out full benchmark |
| RAGTruth | 30 response QA từ 30 nguồn test khác nhau | Critic phát hiện lỗi ở mức response | Tập nhỏ; không phải word/span scorer đầy đủ |
| Cognitive Tutor example | 16.857 tương tác, 587 người, 12 kỹ năng | Ước lượng kết quả tương tác tiếp theo | Example subset; split nhóm tự tạo theo người học |
| Tình huống ràng buộc | 32 ca development, tám họ × bốn chủ đề | Policy action/topic/time/approval | Nhãn đặc tả do AI soạn; chưa phải expert action labels |
| Kho mẫu cục bộ | Ba câu text/table/image × tám cấu hình | Smoke đối sánh và quan sát overhead | Không đại diện chất lượng tổng quát |

Protocol lưu seed, checksum, cấu hình, model requested/actual và phiên bản workflow. Đối sánh cần giữ nguồn, model và budget có thể so sánh. Auto routing phù hợp vận hành nhưng không phù hợp để kết luận một kiến trúc tốt hơn nếu mỗi cấu hình thực tế dùng model khác nhau. Các phép đo sau đã được diễn giải theo loại bài toán và phạm vi tương ứng.

### 6.2.1. Môi trường và cấu hình đo

Nhóm phân biệt cấu hình vận hành được ghi nhận ngày 25/10 với cấu hình của từng thực nghiệm ngày 23/10. Bản kiểm môi trường ghi nhận 12 CPU logic, khoảng 15,45 GiB RAM và Torch CPU. Mô hình embedding văn bản là paraphrase-multilingual-mpnet-base-v2, chiều vector 768. Các công cụ FFmpeg, FFprobe và Tesseract có trong container. Đây là thông tin tại thời điểm kiểm; cấu hình từng phép đo được xác định bằng tệp thông tin thực thi tương ứng.

:::table Thiết lập và phạm vi các phép đo đã thực hiện
| Phép đo | Đầu vào và cấu hình | Cách đọc kết quả |
|---|---|---|
| MultiModalQA | 140 câu dev, tập ứng viên theo câu, đủ 1.266 ảnh; top-k 5 | Đánh giá retrieval; chưa ghép Graph và cross-encoder thành benchmark QA toàn kho |
| RAGTruth | 30 nguồn QA test, một response/nguồn; seed 20261023; gemini-3.1-flash-lite; Critic v9/prompt v8 | Phát hiện lỗi mức response; tách lượt model thăm dò có lỗi |
| Tám cấu hình B0–P3 | Ba câu dev text/table/image, model Lite, top-k 5, seed 20261023 | 24 đầu ra phục vụ kiểm tích hợp; corpus/index chưa đóng băng hoàn toàn |
| Ngân sách Agent của đối sánh cục bộ | 8 bước, 1 replan, 4 tool, 32.000 input/10.000 output token, 240 giây | Ngân sách Agent được ghi riêng; các đường xử lý có chi phí khác nhau |
| Learner replay | Phiên bản Cognitive Tutor example cố định; tách người học train/dev/test | Đo dự đoán trước cập nhật lịch sử, không trộn tương tác tương lai |
| Ràng buộc quyết định | 32 hồ sơ/tình huống development; profile mô phỏng, policy cố định | Kiểm tuân thủ hành động, chủ đề, thời gian và phê duyệt |

Nguồn học liệu kiểm chức năng được tách khỏi các bộ dữ liệu nghiên cứu. Ví dụ Alfa/Bêta dùng để kiểm thứ tự, số liệu và mâu thuẫn; bảng mẫu kiểm đếm hàng và định vị ô; ảnh hình học kiểm đối tượng nhìn thấy; âm thanh mẫu kiểm nội dung phiên âm và mốc thời gian. Đáp án vàng và nhãn hỗ trợ được giữ ở bộ chấm thay vì đưa vào nội dung truy hồi.

### 6.2.2. Định nghĩa chỉ số và đơn vị thống kê

Với câu hỏi q, G_q là tập bằng chứng liên quan và R_q,k là k kết quả đầu. Recall@k đo tỷ lệ bằng chứng liên quan tìm được; Hit@k nhận giá trị 1 khi có ít nhất một bằng chứng đúng. Các giá trị tổng hợp được tính trên tập câu hợp lệ đã xác định trước thực nghiệm.

:::equation Recall@k(q) = |G_q ∩ R_q,k| / |G_q|

:::equation Hit@k(q) = 1 nếu |G_q ∩ R_q,k| > 0, ngược lại bằng 0

Đối với phát hiện lỗi, TP là mẫu lỗi được nhận diện đúng, FP là mẫu đúng bị báo lỗi, FN là mẫu lỗi bị bỏ sót và TN là mẫu đúng được chấp nhận. Precision phản ánh độ đúng của cảnh báo; Recall phản ánh mức phát hiện lỗi. F1 cân bằng hai đại lượng này.

:::equation Precision = TP / (TP + FP); Recall = TP / (TP + FN)

:::equation F1 = 2 × Precision × Recall / (Precision + Recall)

Trong dự đoán kết quả học, p_i là điểm dự đoán và y_i là kết quả đúng/sai. Brier đánh giá bình phương sai số, trong khi log loss phạt mạnh dự đoán chắc chắn nhưng sai. AUC đo khả năng xếp thứ tự giữa mẫu đúng và sai. Các chỉ số này đánh giá dự đoán tương tác, khác với độ hữu ích sư phạm của hành động được đề xuất.

:::equation Brier = (1/N) × Σ_i (p_i − y_i)²

:::equation Log loss = −(1/N) × Σ_i [y_i ln(p_i) + (1 − y_i) ln(1 − p_i)]

Tỷ lệ tuân thủ đồng thời của quyết định là số tình huống đáp ứng toàn bộ ràng buộc chia tổng số tình huống. Token F1 đo chồng lấp từ với đáp án tham chiếu; Citation F1 trong đối sánh cục bộ dựa vào tài liệu và vị trí, không trực tiếp đánh giá quan hệ suy diễn. Khi đánh giá QA MultiModalQA toàn quy trình, bộ chấm danh sách EM/F1 chính thức được áp dụng riêng cho đáp án có cấu trúc phù hợp.

So sánh ghép cặp sử dụng cùng mã câu giữa các phương pháp. Khoảng tin cậy của thử nghiệm dev được trình bày với giới hạn phụ thuộc nguồn. Đối với giai đoạn chính, đơn vị lấy mẫu lại được xác định theo câu/nguồn, người học hoặc họ tình huống; kế hoạch sử dụng 10.000 lần bootstrap và CI95%. Các phân tích phụ và nhiều phép so sánh được tách khỏi giả thuyết chính.

### 6.2.3. Đối sánh chính và kế hoạch thực nghiệm mở rộng

Phép đối sánh chính cho hỏi đáp là P3 với Hybrid RAG B3 trên cùng câu hỏi, kho và mô hình sinh. Đối với phát hiện lỗi, Critic được đối chiếu với bộ phân loại grounding một lần gọi LLM trên cùng source/response/model; các bộ luôn chấp nhận hoặc luôn từ chối chỉ là đối chứng kiểm tra tính hợp lý. Đối với người học, dự đoán tương tác và chất lượng quyết định được đánh giá tách biệt.

:::table Phân biệt kết quả giữa kỳ và kế hoạch đánh giá tiếp nối
| Nhóm | Kết quả hiện có | Đánh giá tiếp theo |
|---|---|---|
| Truy hồi/QA | 140 câu dev trong tập ứng viên | Tối đa 300 câu test đủ tài sản, chưa dùng điều chỉnh; retrieval và QA end-to-end |
| Critic | 30 response QA test và một lượt thăm dò | Tối đa 300 nguồn hợp lệ; comparator grounding cùng mô hình |
| Quyết định | 32 tình huống development và replay lịch sử | 40 ca mới thuộc tám họ; đối sánh cùng profile, policy và bằng chứng |
| Đánh giá hữu ích | Đã chuẩn bị biểu mẫu | 30 cặp hồ sơ–mục tiêu/đầu ra, hai người chấm độc lập khi đủ điều kiện |
| Năm phương pháp gốc | Khảo sát và các cấu hình nội bộ | Xác minh mã/checkpoint, điều kiện nguồn và thiết lập tái lập riêng |

Các cỡ mẫu của giai đoạn tiếp theo thuộc kế hoạch, chưa được gộp vào kết quả ở các mục 6.3–6.8. Dữ liệu được quản lý theo nguồn, revision, checksum và điều kiện sử dụng; phạm vi phân phối lại được xem xét riêng cho từng bộ. Những câu đã được dùng để điều chỉnh phương pháp được nhận diện trước khi chọn tập kiểm tiếp theo.

## 6.3. Kết quả truy hồi đa phương thức

Lượt MultiModalQA phát triển hoàn tất 140 câu và đủ tập ảnh cần dùng. Các phương pháp chạy trên cùng candidate set của từng câu. Đây là phép đo tìm bằng chứng, chưa sinh đáp án bằng toàn pipeline production và chưa đưa graph/cross-encoder của hệ thống vào như cùng một benchmark.

:::table MultiModalQA development: truy hồi trong candidate set
| Cấu hình | Recall@5 | Hit@5 |
|---|---|---|
| BM25 | 65,83% | 81,43% |
| Vector văn bản | 68,89% | 87,14% |
| Fusion văn bản có trọng số | 68,89% | 88,57% |
| Fusion văn bản + ảnh/bảng | 65,17% | 84,29% |

Thêm ảnh/bảng trong cấu hình fusion cố định không cải thiện kết quả chung. Phân tích paired trong artifact ghi chênh lệch Recall@5 khoảng −3,73 điểm phần trăm, CI95% [−10,18; +2,61], với 18 câu tốt hơn, 25 câu kém hơn và 97 câu bằng nhau. Chênh lệch từ các giá trị đã làm tròn có thể khác 0,01 điểm so với số tính trên dữ liệu gốc.

Nhóm câu chỉ ảnh tăng từ 45% lên 72,5%, trong khi nhóm chỉ văn bản giảm từ 77,5% xuống 25%. Kết quả cho thấy tác động của kênh đa phương thức phụ thuộc loại câu hỏi, gợi ý nhu cầu điều chỉnh cơ chế hợp nhất theo ngữ cảnh. Khoảng tin cậy bootstrap theo câu mang tính thăm dò do các câu có thể sử dụng chung nguồn.

![Kết quả truy hồi MultiModalQA trên 140 câu dev; biểu đồ từ artifact lưu ngày 23/10](../submission/submission_figures_20261023/multimodalqa_dev_retrieval.png)

## 6.4. Kết quả kiểm chứng trên RAGTruth

Tập 30 response được chọn trước inference từ các nguồn QA test khác nhau, seed 20261023, không chọn theo nhãn hallucination. Lượt chính dùng model cố định gemini-3.1-flash-lite, Critic v9 và prompt v8. Cả 30 mẫu có output, không lỗi provider trong lượt này. Gold rule và giới hạn nguồn được lưu trong protocol [S1].

:::table RAGTruth: phép kiểm Critic mức response
| Chỉ số | Kết quả |
|---|---|
| Precision | 35,71% |
| Recall | 83,33% |
| F1 | 50,00% |
| TP / FP / FN / TN | 5 / 9 / 1 / 15 |
| Mẫu dương/âm | 6 / 24 |
| Output hợp lệ / lỗi provider | 30 / 0 |

Critic phát hiện năm trong sáu mẫu dương nhưng báo nhầm chín trong 24 mẫu âm. Kết quả cho thấy độ nhạy phát hiện lỗi khá cao trong tập mẫu, song độ chính xác của cảnh báo còn hạn chế. Accuracy đạt 66,67%, thấp hơn mức 80% của đối chứng luôn chấp nhận trên tập lệch lớp. Vì vậy, Precision, Recall và F1 được phân tích cùng ma trận nhầm lẫn.

Một lượt model mạnh hơn được chạy thăm dò trên cùng ID chỉ có chín output hợp lệ và 21 lỗi quota/provider. Nhóm không ghép hai model hoặc chỉ lấy phần còn hợp lệ để công bố kết quả tốt hơn. Các kết quả này cho phép nhận diện false positive của module, chưa đủ chứng minh kiến trúc đa tác tử giảm hallucination end-to-end trên bài toán học liệu.

![Ma trận nhầm lẫn của Critic trên 30 response test đã khóa](../submission/submission_figures_20261023/ragtruth_test_confusion.png)

## 6.5. Đối sánh tám cấu hình nội bộ

Trên ba câu mẫu văn bản, bảng và ảnh, nhóm chạy tám cấu hình với cùng mô hình Lite và top-k 5, thu được đủ 24 đầu ra mà không gặp lỗi nhà cung cấp. B0 là Direct LLM, B1 là BM25+LLM, B2 là Vector RAG, B3 là Hybrid RAG; P0–P3 là các cấu hình của kiến trúc đề xuất. Quy mô này phục vụ kiểm tra tích hợp và khảo sát chi phí ban đầu.

:::table Smoke đối sánh cục bộ cùng ba câu
| Cấu hình | Token F1 | Citation F1 | Median thời gian |
|---|---|---|---|
| B0 | 0,079 | 0,000 | 5,1 giây |
| B1 | 0,191 | 0,111 | 3,1 giây |
| B2 | 0,168 | 0,133 | 3,5 giây |
| B3 | 0,176 | 0,133 | 25,6 giây |
| P0 | 0,126 | 0,267 | 14,0 giây |
| P1 | 0,122 | 0,133 | 26,2 giây |
| P2 | 0,172 | 0,244 | 37,8 giây |
| P3 | 0,202 | 0,333 | 20,5 giây |

Citation F1 ở phép kiểm này dựa trên document/locator matching, không xác nhận entailment từng claim. Token F1 chịu ảnh hưởng bởi độ dài câu trả lời so với đáp án ngắn. Một câu bảng ở cấu hình có Critic bị từ chối; vì vậy 24 output không có nghĩa 24 câu đúng. P2 không có bài toán learner trong ba câu nên không thể lấy hàng P2 để đánh giá cá nhân hóa.

![Đối sánh smoke chất lượng proxy và latency; cỡ mẫu ba câu mỗi cấu hình](../submission/submission_figures_20261023/local_smoke_quality_latency.png)

## 6.6. Đánh giá trạng thái người học và quyết định

### 6.6.1. Dự đoán tương tác tiếp theo

Cognitive Tutor example được nhóm chia thành 352 người học ở tập train, 117 ở tập dev và 118 ở tập test, tương ứng 10.127, 3.530 và 3.200 tương tác. Mỗi dự đoán được tạo trước khi bổ sung đáp án hiện tại vào lịch sử. Tiên nghiệm theo kỹ năng và mô hình logistic chỉ được ước lượng từ tập train. Phiên bản dữ liệu và phép chia được cố định trong cấu hình thực nghiệm.

:::table Dự đoán kết quả tiếp theo trên 3.200 tương tác test
| Phương pháp | AUC | Brier ↓ | Log loss ↓ |
|---|---|---|---|
| Prior chung | 0,5000 | 0,2343 | 0,6614 |
| Prior theo kỹ năng | 0,6250 | 0,2209 | 0,6318 |
| Đáp án gần nhất | 0,5921 | 0,3611 | 4,5229 |
| Trung bình tích lũy cũ | 0,6065 | 0,2763 | 2,0136 |
| Beta(1,1) | 0,6247 | 0,2328 | 0,6565 |
| Logistic từ lịch sử | 0,6638 | 0,2152 | 0,6178 |

Làm trơn Beta giảm mức cực đoan và sai số so với trung bình cũ, nhưng sai số vẫn cao hơn tiên nghiệm theo kỹ năng và logistic trong phép đo này. Kết quả gợi ý khả năng khai thác đặc trưng lịch sử để cải thiện ước lượng. Việc áp dụng sang từng môn học cần đánh giá thêm tính phù hợp miền dữ liệu.

### 6.6.2. Tuân thủ ràng buộc hành động

32 tình huống development gồm cold start, một quan sát, chủ đề không liên quan, chủ đề rõ, phiên học ngắn, yêu cầu kế hoạch, đến hạn ôn và thiếu nguồn. Agent chạy qua ToolRegistry/ranker thật nhưng profile là fixture có nhãn. Nhãn kỳ vọng do AI soạn từ đặc tả, không phải quyết định của chuyên gia giáo dục.

:::table Đối sánh trên 32 tình huống ràng buộc development
| Phương pháp | Đạt mọi ràng buộc | Lỗi provider | Phạm vi thời gian |
|---|---|---|---|
| Weakest-only | 4/32 | 0 | Phần luật nội bộ dưới 1 ms |
| Due-first | 4/32 | 0 | Phần luật nội bộ dưới 1 ms |
| LLM-only cố định | 29/32 | 0 | Median 2.235 ms, tức khoảng 2,235 giây |
| Agent + tool/ranker | 32/32 | 0 | Phần ranker với profile fixture dưới 1 ms |

Đối sánh LLM sử dụng lượt đánh giá cố định ngày 23/10. Khi kiểm tra lại ranker v11 trên cùng 32 tình huống phát triển, toàn bộ ràng buộc tiếp tục được đáp ứng. Thời gian dưới 1 ms phản ánh riêng phép xếp hạng cục bộ; thời gian truy cập dữ liệu, mạng, Chat và Critic được tính ở cấp quy trình.

Các khác biệt cho thấy luật ràng buộc tường minh có thể bảo vệ thời gian, chủ đề và approval. Chưa thể từ ba sai khác của LLM suy ra hành động học của Agent tối ưu hơn về sư phạm. Cần nhãn chuyên gia, đối sánh policy phù hợp và nghiên cứu người dùng trước khi kết luận chất lượng cá nhân hóa hoặc learning gain.

![Hai loại đánh giá: dự đoán trạng thái và tuân thủ quyết định; kết quả lịch sử có phạm vi riêng](../submission/submission_figures_decision_20261023/learning_state_and_decision_constraints.png)

## 6.7. Kiểm thử kỹ thuật và bằng chứng tích hợp

Đợt kiểm thử hồi quy ngày 26/10 ghi nhận 1.735 kiểm thử backend đạt và hai kiểm thử được bỏ qua; mã kiểm tra toàn vẹn trước và sau đợt chạy trùng nhau. Frontend có 43 kiểm thử đạt, đồng thời vượt qua kiểm tra lint, kiểu dữ liệu và build [S7]. Backend sử dụng cơ sở dữ liệu và Redis cô lập, với bộ giả lập nhà cung cấp ở các ca kiểm thử tương ứng. Hai ca bỏ qua liên quan phụ thuộc của bộ chấm evaluation và podcast live tùy chọn.

:::table Bằng chứng kỹ thuật tiêu biểu đã lưu
| Phạm vi | Kết quả ghi nhận | Ý nghĩa |
|---|---|---|
| Backend regression sau cleanup | 1.735 đạt, 2 skip; 505,50 giây | Hồi quy source snapshot, không phải mọi flow live |
| Frontend cùng giai đoạn | 43 test; lint/typecheck/build đạt | Contract UI và chất lượng build theo suite |
| Nộp quiz phía server | 15 kiểm HTTP/DB, 20 kiểm browser sản phẩm sinh thật | Chấm từ answer key, lưu/retry đúng phạm vi |
| Learner Chat live sau đồng bộ policy | 9 kiểm HTTP/DB; 20 kiểm browser reload | Một profile và một luồng diagnostic cụ thể |
| Nguồn mới theo campaign | 10 upload và download khớp hash | Fixture đa định dạng; chưa đại diện mọi codec |
| Đặc tả API/Use Case | 16 kiểm tài liệu đạt | Route/schema/coverage và Word, không phải business E2E |

Lượt hồi quy bổ sung ngày 27/10 sau điều chỉnh storyboard và tokenizer ghi nhận 1.761 kiểm thử backend đạt, hai kiểm thử được bỏ qua; mã kiểm tra toàn vẹn trước và sau lượt chạy trùng nhau [S11]. Đây là một lượt chạy riêng trên cơ sở dữ liệu và Redis cô lập, có bộ giả lập nhà cung cấp ở các ca tương ứng. Kết quả này không thay số liệu của lượt 26/10 và không chứng minh mọi tác vụ sinh bằng tài khoản thật hoặc xuất media đều thành công.

Sau khi hợp nhất Chat ngày 02/11, lượt hồi quy tập trung ghi nhận 549 kiểm thử Chat, Agent, công cụ và giao dịch đạt, với mã kiểm tra toàn vẹn source trước và sau không đổi. Frontend có 75 kiểm thử đạt; kiểm tra kiểu dữ liệu, lint và build thành công. Lượt trình duyệt có 27 kiểm tra đạt trên desktop/mobile và tiếng Việt/Anh, sử dụng xác thực cùng API/SSE mô phỏng. Bộ backend đầy đủ ghi nhận 1.917 kiểm thử đạt và hai ca bỏ qua, nhưng có chỉnh sửa source trong thời gian chạy nên không được xem là kết quả full-suite của snapshot cuối ổn định [S12]. Các phép kiểm này xác nhận phạm vi hồi quy tương ứng, không thay kết quả benchmark, lượt gọi provider thật hoặc nghiệm thu toàn sản phẩm.

Kiểm thử kỹ thuật tập trung vào quyền truy cập, hợp đồng dữ liệu, giao dịch, trạng thái và tương tác giao diện. Đánh giá nội dung AI, an toàn toàn hệ thống và hiệu năng tải lớn được tổ chức thành những nhóm kiểm chứng riêng.

### 6.7.1. Phân nhóm kiểm chứng toàn hệ thống

Kế hoạch kiểm chứng tổ chức 40 nhóm, từ môi trường và danh tính đến nguồn, Chat, Agent, học tập, vận hành và nghiên cứu. Các nhóm có quan hệ phụ thuộc: xác thực và phạm vi dữ liệu được kiểm trước các thao tác sinh; chỉ mục được kiểm trước chất lượng truy hồi; bài làm có nguồn được kiểm trước quyết định cá nhân. Kiểm thử qua trình duyệt, HTTP, cơ sở dữ liệu và nội dung bổ sung cho nhau.

:::table Các tầng kiểm chứng và đầu ra quan tâm
| Tầng | Đối tượng | Đầu ra kiểm chứng |
|---|---|---|
| Danh tính/quyền | Phiên, OTP, OAuth, membership, owner | Từ chối đúng chủ thể; dữ liệu không đổi sau thao tác bị chặn |
| Học liệu | Nhận nguồn, trích xuất, chỉ mục, viewer | Tệp/version/chunk/asset khớp, nguồn mở lại được |
| Chat/Agent | Luồng thống nhất, stream, citation, DAG, tool, Edit | Nội dung, trạng thái, giao dịch và trace nhất quán |
| Học tập | Study, bài làm, observation, recommendation | Lưu đúng người, chống lặp, quyết định có căn cứ |
| Giao diện | Ngôn ngữ/theme, viewport, lỗi mạng | Điều khiển sử dụng được và trạng thái phản ánh máy chủ |
| Vận hành | Migration, backup, lỗi dịch vụ, tải | Khả năng phục hồi, tài nguyên và số liệu độ trễ |
| Nghiên cứu | Dataset, baseline, metric, review | Phạm vi so sánh, thống kê và giới hạn kết luận |

Mục tiêu hiệu năng ban đầu trong kế hoạch là P95 thời gian đến token đầu không quá 5 giây cho Fast và 8 giây cho Standard RAG; P95 kết thúc Agent tương tác không quá 60 giây. Đây là mục tiêu đo, chưa phải mức đã đạt. Kế hoạch tải tách warm-up, cold/warm cache, tối thiểu 30 yêu cầu mỗi nhóm khi đủ quota, mức đồng thời 1/2/4 người dùng và lượt theo dõi liên tục tối thiểu 60 phút. Thời gian của một ca hoặc median ba câu không được dùng để ước lượng bảo đảm P95.

## 6.8. Kết quả Study và media theo từng lượt

Lượt sinh 16 tác vụ ban đầu ngày 26/10 có 11 DONE và năm ERROR. Sau phân tích lỗi và điều chỉnh, lượt v2 hoàn tất flashcard và podcast; lượt v3 hoàn tất compare_sources và study_plan. Kết quả được thống kê theo từng lượt vì nguồn và cấu hình có thay đổi.

:::table Trạng thái Study ở mốc giữa kỳ
| Phạm vi | Kết quả | Cách diễn giải |
|---|---|---|
| Lượt 16 loại ban đầu | 11 DONE, 5 ERROR | Kết quả sinh theo cấu hình đầu |
| Retry v2 | Flashcard, podcast DONE | Hoàn tất sinh nội dung |
| Retry v3 | Comparison, study plan DONE | Kết quả hiển thị được trên trình duyệt |
| Video ở retry v3 | Chưa hoàn tất, ảnh 0/15 | Còn cần hoàn thiện và xuất lại trên phiên bản hiện hành |
| Video kiểm lại ngày 27/10 | Lượt mới và retry vẫn ERROR; retry có 0/15 ảnh đạt | Phân biệt lỗi kế hoạch cảnh với lỗi ảnh gốc/bản chỉnh sửa không qua kiểm OCR; chưa có MP4 mới |
| Media lịch sử 21/10 | MP3 370,872 giây; MP4 241,084 giây/15 ảnh | Tệp đã tải/giải mã của renderer lúc đó, không gán cho renderer mới |

Điều kiện kiểm video là tệp thực tải được, giải mã được, đồng bộ A/V và đạt thời lượng theo protocol; ngoài ra còn cần đánh giá độ đúng và thẩm mỹ hình minh họa. Việc tạo kịch bản hoặc Job chuyển DONE không thay các điều kiện này. Đây là hướng hoàn thiện sản phẩm tiếp theo, không làm thay đổi kết quả đã có của các module truy hồi và quyết định.

## 6.9. Phân tích lỗi và các nguy cơ đối với tính hợp lệ

Về truy hồi, fusion cố định giúp một số câu ảnh nhưng làm giảm câu văn bản. Về verification, Critic còn false positive nên có thể giữ lại ít nội dung hữu ích hơn mong muốn. Về learner state, tín hiệu ít hoặc khác chủ đề không đủ để kết luận điểm yếu. Các nguyên nhân này cần can thiệp khác nhau; không thể xử lý chung bằng tăng quota hoặc hạ ngưỡng chấp nhận.

Về hiệu lực nội tại, các lượt Auto khác model, cache khác trạng thái hoặc budget không đồng nhất có thể gây sai lệch so sánh. Về hiệu lực cấu trúc, token overlap/citation locator matching chưa đo entailment; rule compliance chưa đo lợi ích học. Về khái quát, tập nhỏ, chủ yếu tiếng Anh và candidate scope chưa đại diện toàn kho học liệu tiếng Việt. Về thống kê, nhiều câu cùng nguồn hoặc cùng họ template không phải quan sát độc lập hoàn toàn.

Về vận hành, phạm vi còn cần hoàn thiện gồm các API tương thích cũ, thư viện phụ thuộc, quản lý bí mật và khả năng chịu tải, phục hồi dài hạn. Các hạng mục này được đưa vào kế hoạch phát triển sau giữa kỳ.

## 6.10. Kết luận đánh giá giữa kỳ

Kết quả giữa kỳ xác nhận nhóm đã xây dựng được prototype tích hợp, một runtime bốn vai trò có truy vết và những phép đo cho ba trọng tâm. Native modality đã được hiện thực, nhưng fusion hiện tại chưa cải thiện chung trên tập dev. Critic phát hiện nhiều mẫu lỗi nhưng báo nhầm còn cao. Learner policy tuân thủ đặc tả tốt trên bộ development, song chưa có nhãn hành động tối ưu hoặc learning gain.

Các kết quả xác định bốn hướng nghiên cứu tiếp theo: thích ứng kênh truy hồi, giảm từ chối nhầm, phân tích đánh đổi chất lượng–chi phí điều phối và mở rộng đánh giá cá nhân hóa. Khả năng khái quát trên kho học liệu lớn và hiệu quả đối với người học tiếp tục là nội dung cần kiểm chứng.

# CHƯƠNG 7. TIẾN ĐỘ, KẾ HOẠCH HOÀN THIỆN VÀ KẾT LUẬN

## 7.1. Tổng hợp mức độ hiện thực

:::table Ma trận tiến độ theo ba trọng tâm đề tài
| Trọng tâm | Phần đã hiện thực | Bằng chứng hiện có | Phần tiếp theo |
|---|---|---|---|
| Đa tác tử tự chủ | Bốn vai trò, typed DAG, registry, budget, trace và recovery giới hạn | Source, regression, một số phép kiểm live | Đối sánh công bằng, ablation và fault/soak |
| Học liệu đa phương thức | Canonical blocks, image/table native index, provenance và retrieval | Upload fixture, candidate retrieval dev, Chat mẫu | Fusion thích ứng và QA toàn corpus |
| Quyết định học cá nhân | Server quiz grading, learner profile, diagnostic/ranker, approval | Learner replay và 32 constraint cases | Expert labels và nghiên cứu người học |
| Sản phẩm tích hợp | Kho, Chat, Study, bộ nhớ và cấu hình AI | API/browser/DB receipts theo phạm vi | Media hiện hành, hardening và nghiệm thu còn lại |

Tiến độ được tổng hợp theo đầu ra của từng nhóm công việc, phạm vi đã kiểm tra và nhiệm vụ tiếp nối. Hệ thống đã có nguyên mẫu tích hợp để tiến hành đánh giá, trong khi đối sánh khoa học và nghiên cứu với người học được tiếp tục ở giai đoạn sau.

## 7.2. Phân công hai thành viên

Các mốc gần nhất gồm hoàn thiện gói thực nghiệm ngày 23/10, mở rộng kiểm chứng từ ngày 24–25/10 và kiểm tiếp các luồng nguồn, chấm điểm, quyết định ngày 26/10. Báo cáo giữa kỳ tổng hợp những kết quả này để xác định phần đã có dữ liệu và nhiệm vụ tiếp nối.

:::table Các mốc công việc và sản phẩm đã ghi nhận
| Mốc | Nội dung | Sản phẩm |
|---|---|---|
| Tuần 4–9 | Khảo sát, tích hợp RAG/Agent và chức năng học tập | Báo cáo tiến độ theo tuần, mã nguồn và tài liệu thiết kế |
| 23/10/2026 | Đánh giá module truy hồi, Critic và learner | Manifest, dự đoán, thống kê và biểu đồ |
| 24–25/10/2026 | Kiểm phạm vi chức năng, quyền và tương tác | Kế hoạch, sổ ca kiểm và các lượt hồi quy |
| 26/10/2026 | Kiểm nguồn mới, chấm điểm máy chủ và learner policy | Kết quả API/DB/browser và các ca Study tiếp nối |
| Giai đoạn sau giữa kỳ | Mở rộng đối sánh và đánh giá độc lập | Gói dữ liệu/cấu hình và kết quả theo kế hoạch |

Nhóm gồm Đặng Thùy Vân (52300082) và Hoàng Công Tài Thế (52300065). Kế hoạch phân công giai đoạn sau giữa kỳ được tổ chức theo chuyên môn và sản phẩm đầu ra; các phần tích hợp và đánh giá được hai thành viên phối hợp kiểm tra.

:::table Phân công triển khai và kiểm chứng giai đoạn tiếp theo
| Thành viên | Phụ trách chính | Phối hợp / sản phẩm kiểm tra |
|---|---|---|
| Đặng Thùy Vân – 52300082 | Tổng quan nghiên cứu; chuẩn bị mẫu/nhãn; Use Case và review trải nghiệm học | Kiểm nguồn, protocol blind review, biểu mẫu đánh giá và nội dung báo cáo |
| Hoàng Công Tài Thế – 52300065 | Backend Agent/RAG/learner; tích hợp pipeline và công cụ đo | Manifest, runner, regression, vận hành và thống kê latency/token |
| Cả hai thành viên | Kiểm chéo chức năng, phân tích kết quả và trình diễn | Review không biết cấu hình khi chấm; thống nhất kết luận với giảng viên |

## 7.3. Kế hoạch nghiên cứu sau giữa kỳ

:::table Các gói công việc dự kiến sau mốc báo cáo
| Gói | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| G1 | Chốt RQ, baseline và phạm vi T1/T2/T3 với giảng viên | Protocol có phiên bản, metric chính và quy tắc lỗi |
| G2 | Kiểm dữ liệu, license, corpus/index snapshot | Split/checksum và pipeline tái lập được |
| G3 | Cải thiện fusion/selection trên train/dev | Chốt config trước test, không chỉnh theo output test cũ |
| G4 | Đo Critic và false refusal trên tập mới phù hợp | Nhãn độc lập và taxonomy lỗi; giữ cả kết quả âm |
| G5 | Đối sánh B3 với P0/P1/P3 và ablation quan trọng | Cùng model/budget công bố; báo latency/token và lỗi |
| G5a | Xác minh và tái lập DrQA, RAG, Self-RAG, CRAG, MAIN-RAG | Mã/checkpoint và task tương thích; kết quả tách với adaptation nội bộ |
| G6 | Mở rộng đánh giá quyết định học tập | Expert action labels; learner study nếu được phép và đủ điều kiện |
| G7 | Hoàn thiện sản phẩm và gói tái lập | Gate kỹ thuật, media, bảo mật, tài liệu và demo có receipt |

Các gói công việc được sắp xếp theo quan hệ phụ thuộc: hoàn thiện giao thức thực nghiệm và dữ liệu trước, sau đó cải thiện phương pháp, đánh giá và đóng gói sản phẩm. Tiến độ chi tiết được điều chỉnh theo lịch học phần và trao đổi với giảng viên hướng dẫn.

### 7.3.1. Thiết kế khảo sát loại bỏ thành phần

:::table Các khảo sát thành phần dự kiến
| Thành phần thay đổi | Đại lượng quan tâm |
|---|---|
| Bỏ Critic | Chất lượng nhận định/trích dẫn, từ chối nhầm và token |
| Bỏ truy hồi sửa sai | Tỷ lệ phục hồi câu thiếu bằng chứng, số vòng và độ trễ |
| Bỏ Graph | Truy hồi và trả lời câu cần quan hệ giữa nguồn |
| Bỏ kênh ảnh/bảng native | Recall/QA theo nhóm phương thức trên cùng biểu diễn văn bản |
| Bỏ bảo toàn locator | Khả năng mở đúng vị trí nguồn và độ đúng trích dẫn |
| Router so với luôn dùng Agent | Chi phí câu đơn giản và mức hoàn thành câu phức tạp |
| Quyết định có/không ràng buộc | Mức tuân thủ chủ đề, thời gian, bằng chứng và phê duyệt |

Mỗi khảo sát thay đổi một cơ chế chính, giữ các thành phần còn lại và công bố ngân sách áp dụng. Các cấu hình bỏ điều kiện an toàn chỉ thuộc môi trường đánh giá, không trở thành chính sách vận hành.

### 7.3.2. Đánh giá độc lập và bàn giao

Phiếu đánh giá gồm câu hỏi, nguồn và đầu ra đã ẩn tên cấu hình. Người chấm đánh giá mức hỗ trợ dữ kiện, mức phù hợp, độ đúng trích dẫn và tính hợp lý của giới hạn trả lời. Đối với quyết định học tập, rubric bổ sung liên quan mục tiêu, an toàn, căn cứ và lý do lựa chọn. Kế hoạch sử dụng hai người chấm khi đủ điều kiện, ghi bất đồng và thống nhất sau chấm độc lập; đánh giá do AI hỗ trợ được lưu riêng.

Nghiên cứu tác động học tập cần người tham gia tự nguyện, đồng ý sử dụng dữ liệu, bài kiểm trước–sau tương đương và đối chứng phù hợp. Khi chưa thực hiện thiết kế này, kết luận tập trung vào chất lượng dự đoán và tuân thủ ràng buộc. Gói bàn giao gồm mã nguồn theo phiên bản, cấu hình không chứa bí mật, lược đồ, tài liệu API/UC, bộ hình, dữ liệu thực nghiệm được phép phân phối và thông tin tải lại các nguồn ngoài.

## 7.4. Công việc kỹ thuật ưu tiên

Nhóm ưu tiên hoàn tất xuất video trên phiên bản hiện hành, bao gồm kiểm tra ảnh, công thức và đo tệp MP4. Các hạng mục vận hành tiếp nối gồm rà soát API cũ, cập nhật thư viện và quản lý bí mật. Auto Router được mở rộng khả năng ghi nhận dữ liệu vận hành, thống kê TTFT/p95 và đồng bộ trạng thái để làm cơ sở cho nghiên cứu xếp hạng xuyên nhà cung cấp.

Đối với tác tử, hướng tối ưu là giảm vòng xử lý lặp bằng bộ đệm bằng chứng đúng phạm vi và tái sử dụng kết quả xác minh khi nội dung, nguồn và chính sách không đổi. Các điều kiện phát hành tiếp tục được duy trì trong quá trình tối ưu. Đối với truy hồi đa phương thức, nhóm nghiên cứu lựa chọn trọng số và kênh theo câu hỏi. Đối với cá nhân hóa, giai đoạn tiếp theo bổ sung đánh giá độc lập về chất lượng hành động và tiếp tục sử dụng chẩn đoán khi hồ sơ còn thiếu dữ liệu.

## 7.5. Rủi ro và phương án kiểm soát

:::table Rủi ro chính và hướng giảm thiểu
| Rủi ro | Tác động | Kiểm soát |
|---|---|---|
| Phạm vi quá rộng | Có nhiều tính năng nhưng thiếu kết luận nghiên cứu | Ưu tiên ba trọng tâm, phân tách T1/T2 và T3 |
| Quota/provider không ổn định | Thiếu output, so sánh lệch model | Khóa model cho thí nghiệm; lưu lỗi, không thay âm thầm |
| Leakage hoặc tune theo test | Điểm số cao giả | Chốt selection/config trước inference, dùng tập mới sau sửa |
| Judge có false positive | Từ chối phần trả lời đúng | Nhãn độc lập và phân tích precision/recall thay accuracy đơn lẻ |
| Learner signal yếu | Đề xuất cá nhân không có căn cứ | Source/confidence gate và diagnostic |
| Nhận xét thẩm mỹ media chủ quan | Gate cấu trúc đạt nhưng người dùng không hài lòng | Review hình/nội dung độc lập và kiểm tệp thực |
| Lẫn test với nghiệm thu | Tuyên bố vượt phạm vi bằng chứng | Giữ ledger theo mã, không cộng subcheck thành PASS |

## 7.6. Kết luận

Trong giai đoạn giữa kỳ, nhóm đã phát triển TheDocAI thành prototype hỗ trợ quản lý và phân tích học liệu với bằng chứng đa phương thức, điều phối bốn vai trò Agent và đề xuất hành động học tập có ràng buộc. Các thành phần được liên kết bằng hợp đồng có kiểu, định danh nguồn, ngân sách và trạng thái bền vững. Quyết định cá nhân dựa trên quan sát có nguồn, còn hành động cần đồng ý được tách khỏi phần trả lời thông thường.

Thực nghiệm ban đầu giúp làm rõ cả khả năng và giới hạn: truy hồi native có lợi ở nhóm ảnh nhưng chưa cải thiện tổng thể; Critic phát hiện lỗi nhưng còn báo nhầm; rule/ranker giữ ràng buộc tốt nhưng chưa chứng minh lợi ích học tập. Vì vậy, đóng góp quan trọng ở mốc giữa kỳ là nền tảng hiện thực có thể quan sát và một protocol đánh giá minh bạch, tạo điều kiện cho đối sánh khoa học tiếp theo.

Trong giai đoạn tiếp theo, nhóm tập trung kiểm chứng các giả thuyết trọng tâm dưới sự hướng dẫn của TS. Lê Văn Vang, mở rộng đối sánh và đánh giá độc lập. Kết quả nghiên cứu được kỳ vọng làm rõ điều kiện sử dụng hiệu quả của tác tử, truy hồi đa phương thức và quyết định học tập có ràng buộc.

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

[S1] Nhóm TheDocAI, Đặc tả bài toán nghiên cứu và protocol thực nghiệm, phiên bản 0.4, đối chiếu bổ sung 26/10/2026: docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md.

[S2] Nhóm TheDocAI, Kiến trúc bốn Agent và source contracts hiện hành: docs/FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md; server/app/services/agentic/; server/app/services/agents/.

[S3] Nhóm TheDocAI, Pipeline tiền xử lý và source chỉ mục đa phương thức: docs/DOCUMENT_PREPROCESSING_PIPELINE.md; server/app/services/documents/multimodal_index_service.py; server/app/services/search/.

[S4] Nhóm TheDocAI, Tổng hợp thực nghiệm ngày 23/10/2026: docs/reports/submission/SUBMISSION_STATUS_2026_10_23.md; prediction và manifest tương ứng trong server/evaluation/results/20261023_submission_*.

[S5] Nhóm TheDocAI, Protocol và kết quả quyết định học tập: docs/research/LEARNING_DECISION_PROTOCOL.md; docs/reports/history/LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md.

[S6] Nhóm TheDocAI, Campaign kiểm chứng và Study follow-up ngày 25–27/10/2026: docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md; FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md. Các lượt retry được lưu riêng trong server/evaluation/results/final_verification_campaign/, gồm 20261026_remaining_tasks_live_v3.json, 20261027_native_lesson_live_v6.json và 20261027_native_lesson_retry_v7.json.

[S7] Nhóm TheDocAI, Kết quả kiểm thử hồi quy ngày 26/10/2026: server/evaluation/results/final_verification_campaign/20261026_source_cleanup_v1/receipt.json; tests.xml; pytest.log.

[S8] Nhóm TheDocAI, Đặc tả API và Use Case theo source/OpenAPI ngày 26/10/2026: docs/specifications/README.md; api_inventory.json; use_cases_vi.json; specification_manifest.json.

[S9] Nhóm TheDocAI, Thiết kế lược đồ và sơ đồ hệ thống ngày 26/10/2026: docs/uml/report/schema.json; schema_dictionary.md; docs/uml/report_sources/.

[S10] Nhóm TheDocAI, Đối chiếu bổ sung cơ chế nạp nguồn, bộ nhớ và xếp hạng ngày 27/10/2026: docs/uml/06_chat_full_flow.puml; server/app/services/conversation/chat_pipeline.py; server/app/services/rag_patterns/orchestration/evidence_first.py; server/app/services/search/hybrid_retriever_service.py; server/app/services/core/reranker_service.py; server/app/services/memori/; server/app/queue/tasks/memori_tasks.py. Tham số mặc định trong mã nguồn được phân biệt với cấu hình của các phép đo ngày 23–26/10.

[S11] Nhóm TheDocAI, Hồi quy backend và đối chiếu cơ chế truy hồi, Study ngày 27/10/2026: server/evaluation/results/final_verification_campaign/20261027_all_backend_storyboard_final_v3/receipt.json; tests.xml; server/app/services/agents/evidence_agent.py; server/app/services/agentic/adapters/retrieval_tools.py; server/app/services/study/study_practice_service.py; server/app/services/study/study_visual_service.py.

[S12] Nhóm TheDocAI, Hợp nhất Chat và kiểm hồi quy ngày 02/11/2026: docs/chat_modes_matrix.md; docs/reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md; server/evaluation/results/unified_chat_20261102/focused_v3/; server/evaluation/results/unified_chat_20261102/full_v1/; server/evaluation/results/unified_chat_20261102/browser_v4/. Giữ riêng receipt hạ tầng không chạy được và các lượt có thay đổi source.
