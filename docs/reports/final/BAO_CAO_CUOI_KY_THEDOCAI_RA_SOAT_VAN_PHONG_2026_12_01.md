# TÓM TẮT

TheDocAI là hệ thống hỗ trợ người học khai thác tài liệu, nhận câu trả lời có dẫn nguồn và lựa chọn nội dung học tiếp. Sản phẩm gồm Chat, Agent riêng, nhóm Agent và Trợ lý Sổ tay. Các chức năng này dùng chung dịch vụ truy hồi và lưu trữ, nhưng có phạm vi hội thoại, dữ liệu và quyền truy cập riêng.

Agent riêng tự chọn công cụ trong giới hạn của mỗi lượt chạy. Với nhóm Agent, trưởng nhóm giao các nhiệm vụ có quan hệ phụ thuộc cho những thành viên chạy độc lập; từng kết quả được lưu kèm nguồn trước khi trưởng nhóm tổng hợp. Phần hỗ trợ học tập dựa trên các quan sát có nguồn, phân biệt bài làm có trợ giúp với kết quả đánh giá độc lập và yêu cầu người dùng đồng ý trước khi thực hiện hành động làm thay đổi dữ liệu.

Đánh giá sử dụng MultiModalQA, RAGTruth, dữ liệu Cognitive Tutor và các tình huống tích hợp. Trên 140 câu hỏi MultiModalQA, cấu hình RAG đạt F1 42,23%, so với 24,87% của mô hình trả lời trực tiếp và 31,64% của quy trình có bước kiểm chứng. Phép thử bảo toàn ngữ cảnh trên ba truy vấn giữ được 15/15 chi tiết, so với 11/15 khi rút gọn câu văn. Trên dữ liệu lịch sử người học, SAKT đạt AUC 0,748469; phương pháp ước lượng Beta của sản phẩm đạt 0,661616. Chính sách chọn hành động đáp ứng 32/32 tình huống phát triển. Nhóm Agent hoàn thành ba nhiệm vụ trong một ca tích hợp. Ở đợt đối sánh riêng gồm tám cặp, chỉ hai câu trả lời RAG được công bố; chưa có câu trả lời cuối của Agent hoặc nhóm Agent để chấm độc lập. Báo cáo chưa có thử nghiệm đo tác động của TheDocAI lên kết quả học tập của người dùng.

Từ khóa: đa tác tử; tự chủ có ràng buộc; học liệu đa phương thức; RAG; bằng chứng; kiểm chứng; quyết định học tập cá nhân; TheDocAI.

## Từ viết tắt và mã cấu hình

| Ký hiệu | Ý nghĩa trong báo cáo |
|---|---|
| Agent | Tác tử AI được giao mục tiêu và tập công cụ cụ thể |
| B0 | Mô hình ngôn ngữ trả lời trực tiếp, không truy hồi tài liệu |
| Claim | Trong điều phối nhóm: quyền nhận riêng một nhiệm vụ; trong kiểm chứng: một nhận định cần đánh giá |
| D1–D3 | Ba đóng góp: giữ liên kết nguồn; điều phối nhóm theo trạng thái nhiệm vụ; hỗ trợ chọn hoạt động học từ dữ liệu có nguồn |
| Evidence | Bản ghi bằng chứng gồm nội dung, nguồn và vị trí trong tài liệu |
| Critic | Bước kiểm tra nhận định trong câu trả lời so với bằng chứng |
| Lead | Trưởng nhóm Agent, nhận kết quả thành viên và tổng hợp theo yêu cầu |
| M02 | Cấu hình RAG dùng truy hồi tài liệu trước khi sinh câu trả lời |
| M03 / M04 / M05 | Các cấu hình đối sánh lần lượt theo ReAct, MM-ReAct và Magentic-One; M05 dùng hai chuyên gia chạy tuần tự, không phải nhóm Agent của sản phẩm |
| P0 / P1 | Quy trình hỏi đáp có bằng chứng, lần lượt không có và có bước Critic |
| P2 / P3 | Cấu hình quy trình có quyết định học tập có điều kiện / quy trình nhiều bước theo quan hệ phụ thuộc |
| RQ1–RQ4 | Bốn câu hỏi nghiên cứu về truy hồi, kiểm chứng, điều phối tác tử và quyết định học tập |
| TP / FP / FN / TN | Phát hiện đúng lỗi / cảnh báo nhầm / bỏ sót lỗi / nhận diện đúng trường hợp không lỗi |
| Worker | Trong nhóm Agent là thành viên đang xử lý nhiệm vụ; trong hạ tầng là tiến trình chạy nền |



# CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI VÀ BÀI TOÁN NGHIÊN CỨU

## 1.1. Giới thiệu đề tài

Đề tài “Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân” tập trung xây dựng trợ lý học tập làm việc với nhiều loại tài liệu, trả lời dựa trên nguồn và hỗ trợ chọn nội dung học tiếp. TheDocAI hiện thực các chức năng này trong một sản phẩm web. Báo cáo đánh giá cách hệ thống tìm bằng chứng, kiểm tra câu trả lời và sử dụng dữ liệu học tập để đề xuất hành động.

Một câu hỏi học tập phức tạp thường vượt quá khả năng của thao tác tìm đoạn văn gần nghĩa rồi đưa toàn bộ đoạn đó cho mô hình ngôn ngữ. Người học có thể yêu cầu đối chiếu bài giảng, đọc bảng tính, giải thích hình minh họa, phân biệt mâu thuẫn giữa nguồn và lập kế hoạch phù hợp với lịch sử làm bài. Mỗi yêu cầu đặt ra một loại điều kiện đúng khác nhau: dữ kiện phải có nguồn; hình phải được hiểu từ dữ liệu ảnh; bảng phải giữ cấu trúc; đề xuất cá nhân phải dựa trên quan sát của đúng người học. Một câu trả lời trôi chảy chưa đáp ứng đồng thời các điều kiện này.

Báo cáo trình bày bài toán, cơ sở lý thuyết, phân tích yêu cầu, kiến trúc, hiện thực và đánh giá hệ thống TheDocAI. Nội dung tập trung vào ba vấn đề: phối hợp tác tử có kiểm soát, phân tích bằng chứng đa phương thức và lựa chọn hành động học tập dựa trên quan sát cá nhân. Thực nghiệm đánh giá các thành phần trên dữ liệu chuẩn và khảo sát khả năng phối hợp của hệ thống qua các tình huống tích hợp.

## 1.2. Lý do chọn đề tài

Học liệu số có thể gồm văn bản trong PDF, trang slide, bảng dữ liệu, ảnh chứa sơ đồ và bản ghi âm. Nếu tất cả được chuyển thành một chuỗi văn bản, thông tin về bố cục, quan hệ hàng–cột và nội dung thị giác có thể bị mất. Ngược lại, chỉ gửi ảnh cho một mô hình thị giác cũng không giải quyết việc truy tìm đúng nguồn trong kho, quản lý phiên bản hoặc định vị lại bằng chứng. Vì vậy, đa phương thức cần được thể hiện xuyên suốt quá trình tiếp nhận, biểu diễn, lập chỉ mục, truy hồi và kiểm chứng.

Về tương tác học tập, người dùng cần biết hệ thống đang dựa vào đâu và phần nào chưa đủ căn cứ. Một cơ chế từ chối toàn bộ bằng câu mẫu có thể an toàn về hình thức nhưng làm mất các kết luận đã được nguồn hỗ trợ. Đề tài lựa chọn hướng trả lời từng phần có kiểm chứng: giữ phần có căn cứ, nêu đúng khoảng trống và chỉ đề xuất hành động thay thế trong giới hạn cho phép.

Về cá nhân hóa, lịch sử hội thoại không tự trở thành bằng chứng đánh giá năng lực. Hệ thống cần phân biệt lời người dùng tự kể, kết quả quiz được máy chủ chấm và tự đánh giá flashcard. Chỉ khi số quan sát, mức tin cậy và chủ đề phù hợp mới có thể xếp hạng hành động học tập. Khi chưa đủ dữ liệu, đề xuất bài chẩn đoán ngắn phù hợp hơn việc khẳng định người học yếu một khái niệm cụ thể.

## 1.3. Mục tiêu và câu hỏi nghiên cứu

### 1.3.1. Mục tiêu tổng quát

Mục tiêu của đề tài là xây dựng và đánh giá hệ thống AI đa tác tử có ràng buộc để phân tích nhiều loại học liệu và hỗ trợ lựa chọn hoạt động học. Hệ thống tập trung vào ba việc: giữ liên kết giữa câu trả lời và nguồn; điều phối Agent riêng và nhóm Agent theo trạng thái nhiệm vụ, trong ngân sách chung; dùng quan sát có nguồn để đề xuất bước học tiếp. Quy trình thu thập và kiểm tra bằng chứng là một nhánh hỏi đáp, không phải toàn bộ kiến trúc nhóm Agent.

### 1.3.2. Mục tiêu cụ thể

• Xây dựng biểu diễn bằng chứng thống nhất, giữ nguồn, phiên bản, modality và vị trí như trang, vùng ảnh, sheet/ô hoặc khoảng thời gian.

• Phân biệt quy trình hỏi đáp nội bộ với Agent độc lập và Team do người dùng cấu hình; hiện thực vòng hành động, phân công nhiệm vụ, điều kiện chạy và tổng hợp kết quả trong ngân sách chung.

• Bảo toàn đường Chat đơn giản và RAG một bước; chỉ khởi chạy quy trình đa tác tử khi yêu cầu cần nhiều bước hoặc trạng thái người học.

• Kiểm tra các nhận định factual trước phát hành; giới hạn số vòng sửa và truy hồi bổ sung; lưu được kết quả và dấu vết thực thi.

• Mô hình hóa tín hiệu học tập có nguồn, xếp hạng hành động và yêu cầu phê duyệt với thay đổi dài hạn hoặc hành động cần đồng ý.

• Xây dựng protocol thực nghiệm có cấu hình khóa, dữ liệu tách biệt, kết quả lỗi và giới hạn kết luận rõ ràng.

Bảng 1.1. Câu hỏi nghiên cứu và bằng chứng cần thu thập

| Mã | Câu hỏi | Phép kiểm phù hợp |
|---|---|---|
| RQ1 | Ảnh/bảng native có cải thiện truy hồi so với văn bản, và thông tin cần thiết có được giữ tới bước sinh? | Đóng góp thứ nhất; mục 6.3: Recall và Hit trên MultiModalQA; phép thử giữ chi tiết được báo riêng. |
| RQ2 | Kiểm chứng có giảm nhận định không được hỗ trợ mà không từ chối quá mức? | Đóng góp thứ nhất; mục 6.5 và 6.8: so sánh cấu hình có và không có Critic, độ chính xác, độ bao phủ và số cảnh báo nhầm. Trích dẫn hợp lệ chưa đủ để kết luận nội dung đúng. |
| RQ3 | Điều phối theo nhiệm vụ hoàn tất yêu cầu nhiều bước thế nào trong ngân sách chung? | Đóng góp thứ hai; mục 6.6–6.7: đối sánh RAG, Agent và nhóm Agent theo trạng thái nhiệm vụ, đầu ra, lượng token và thời gian. |
| RQ4 | Trạng thái người học hỗ trợ quyết định phù hợp và cải thiện học tập so với lộ trình cố định thế nào? | Đóng góp thứ ba; mục 6.9–6.10: đánh giá dự đoán trạng thái, điều kiện chọn hành động và luồng kỹ thuật. Chưa có nghiên cứu đối chứng với người học nên chưa kết luận về hiệu quả học tập. |

Các ký hiệu RQ, D, B, M và P được giải thích trong bảng từ viết tắt ở đầu báo cáo. Cấu hình và ngân sách của từng phép đối sánh được mô tả tại Chương 6.

Các giả thuyết nghiên cứu xem xét đồng thời chất lượng và chi phí xử lý. Việc bổ sung kênh ảnh, bảng hoặc tăng số bước điều phối có thể mở rộng phạm vi bằng chứng nhưng cũng làm tăng nhiễu, lượng token và thời gian phản hồi. Vì vậy, thực nghiệm phân tích cả mức cải thiện lẫn các trường hợp suy giảm chất lượng.

## 1.4. Đối tượng, phạm vi và giới hạn

Đối tượng kỹ thuật là các yêu cầu học tập trên kho học liệu thuộc workspace, các bằng chứng được truy hồi và các quan sát học tập của chính người sử dụng. Đối tượng nghiên cứu gồm chất lượng truy hồi, kiểm chứng nhận định, điều phối tác vụ và tính hợp lệ của quyết định có ràng buộc. Nhóm không huấn luyện một mô hình nền mới và không xem các thư viện OCR, ASR hoặc embedding là đóng góp thuật toán tự phát triển.

Phạm vi hiện thực gồm văn bản, ảnh được truy hồi bằng biểu diễn ảnh và bảng giữ cấu trúc hàng, cột. Âm thanh chủ yếu được xử lý qua bản phiên âm có mốc thời gian; với YouTube, hệ thống dùng bản chép lời. Hiện chưa hỗ trợ phân tích trực tiếp video đầu vào liên tục; một số dữ liệu video cũ chỉ được xử lý qua bản chép lời và hình đại diện. Chức năng tạo video bài giảng là sinh nội dung đầu ra, không phải khả năng phân tích video đầu vào.

Phạm vi cá nhân hóa là hỗ trợ lựa chọn bước học tiếp, không tự động quyết định thay người học trong mọi trường hợp. Chưa có thử nghiệm nhân quả đủ điều kiện để khẳng định tăng điểm thi hoặc learning gain. Các điểm priority, confidence và expected benefit hiện có là heuristic theo thuật toán, không phải xác suất hiệu quả học tập đã được hiệu chuẩn.

## 1.5. Phương pháp thực hiện

Đề tài kết hợp phát triển phần mềm với thực nghiệm trên bộ dữ liệu có nhãn và kiểm tra các luồng tích hợp. Kiểm thử phần mềm xác nhận các điều kiện dữ liệu, quyền và trạng thái; bộ đánh giá có nhãn được dùng để chấm chất lượng đầu ra. Báo cáo trình bày riêng kết quả bộ đánh giá, kiểm tra kỹ thuật và dữ liệu lịch sử người học. Các phép kiểm kỹ thuật không được xem là bằng chứng về hiệu quả học tập.

Dữ liệu và cấu hình thực nghiệm được quản lý bằng tệp kê khai, seed, mã kiểm tra toàn vẹn và phiên bản phương pháp. Các phép so sánh sử dụng cùng câu hỏi, nguồn và mô hình trong phạm vi ngân sách đã xác định. Kết quả trên tập phát triển, tập kiểm tra và kiểm thử triển khai được thống kê riêng để bảo đảm tính nhất quán khi phân tích.

## 1.6. Ý nghĩa và đóng góp của đề tài

Đề tài giải quyết bài toán chuyển từ khai thác học liệu sang lựa chọn bước học tiếp có căn cứ, trong điều kiện nhiều loại nguồn, nhiều tác tử và dữ liệu người học chưa đầy đủ. TheDocAI liên kết nguồn học liệu, kết quả công việc và hành động học bằng các hợp đồng dữ liệu và điều kiện kiểm tra được. Ba đóng góp kỹ thuật chính được xác định theo vấn đề mà từng cơ chế giải quyết.

Đóng góp thứ nhất (D1) là giữ liên kết giữa câu trả lời và nguồn học liệu. Mỗi đoạn trích, bảng hoặc ảnh được lưu cùng định danh, phiên bản và vị trí trong tài liệu. Ở quy trình có kiểm chứng, các nhận định được đối chiếu với nguồn trước khi công bố. Khi một tác tử chuyển kết quả cho tác tử khác, phần trao đổi vẫn phải trỏ về nguồn ban đầu và được kiểm tra theo quyền truy cập. Cơ chế này giúp người đọc xác định căn cứ của câu trả lời và tránh dùng lại kết luận khi tài liệu đã thay đổi. Thiết kế nằm ở Chương 4; các phép đo liên quan được trình bày tại mục 6.3, 6.5 và 6.8.

Đóng góp thứ hai (D2) là điều phối nhóm theo trạng thái công việc. Mỗi nhiệm vụ có mục tiêu, người phụ trách và quan hệ phụ thuộc; một nhiệm vụ chỉ được một thành viên nhận tại một thời điểm. Các thành viên chạy trong ngân sách chung, lưu kết quả và nguồn trước khi trưởng nhóm tổng hợp. Cách tổ chức này nhằm hạn chế giao trùng việc, thất lạc kết quả và báo hoàn tất khi yêu cầu mới được xử lý một phần. Mục 6.7 trình bày một tình huống tích hợp trong đó ba nhiệm vụ chạy chồng thời gian, từng thành viên gửi kết quả riêng và trưởng nhóm đưa ra phần tổng hợp.

Đóng góp thứ ba (D3) là dùng dữ liệu có nguồn để hỗ trợ chọn hoạt động học tiếp. Hệ thống tách kết quả được chấm khỏi lời tự thuật và hoạt động tự đánh giá, sau đó ước lượng trạng thái theo từng khái niệm. Chính sách chỉ xếp hạng hành động khi chủ đề, số quan sát và độ tin cậy đạt điều kiện; nếu chưa đủ dữ liệu, hệ thống ưu tiên bài chẩn đoán. Những hành động cần sự đồng ý chỉ được thực hiện khi chấp thuận còn hiệu lực. Mục 6.9 đánh giá dự đoán trên dữ liệu lịch sử; mục 6.10 kiểm tra việc áp dụng các điều kiện này.

TheDocAI sử dụng các phương pháp truy hồi và biểu diễn đa phương thức đã được nghiên cứu trong RAG và MuRAG [1], [2]. Cách sử dụng công cụ và điều phối tác tử có liên hệ với ReAct, MM-ReAct và Magentic-One [6], [13], [14]. SAKT [12] được dùng làm mô hình đối chứng khi dự đoán trạng thái người học. Phần hiện thực của đề tài tập trung vào việc kết nối ba khâu: bằng chứng từ tài liệu, phối hợp công việc và lựa chọn hoạt động học. Các phép đo trong Chương 6 đánh giá từng khâu và các tình huống tích hợp.

Bảng 1.2. Liên kết bài toán, đóng góp và đánh giá

| Bài toán | Đóng góp và cơ chế | Câu hỏi / phép đo |
|---|---|---|
| Khai thác nhiều loại học liệu mà không mất căn cứ | Giữ bằng chứng có nguồn, truy hồi nhiều kênh, bảo toàn cấu trúc và kiểm tra trước khi công bố | Câu hỏi 1–2; phép đo truy hồi, giữ chi tiết, hỏi đáp và kiểm chứng |
| Yêu cầu nhiều bước dễ trùng việc, mất kết quả hoặc vượt ngân sách | Điều phối Agent theo nhiệm vụ có phụ thuộc, quyền nhận việc riêng, ngân sách chung và kết quả được lưu trước khi tổng hợp | Câu hỏi 3; chạy tích hợp và đối sánh RAG–Agent–nhóm Agent |
| Không biết bước học tiếp khi quan sát ít hoặc không đáng tin | Ước lượng trạng thái người học từ quan sát có nguồn; kiểm điều kiện, chẩn đoán khi thiếu dữ liệu và yêu cầu phê duyệt khi cần | Câu hỏi 4; dự đoán và kiểm tra điều kiện; chưa đo tác động đến kết quả học tập |

## 1.7. Bố cục báo cáo

Báo cáo gồm bảy chương. Chương 1 nêu bài toán và mục tiêu; Chương 2 trình bày cơ sở lý thuyết; Chương 3 phân tích yêu cầu; Chương 4 mô tả phương pháp và kiến trúc; Chương 5 trình bày sản phẩm; Chương 6 phân tích thực nghiệm; Chương 7 trả lời các câu hỏi nghiên cứu và nêu giới hạn. Danh sách thuộc tính và đặc tả API được để trong tài liệu kỹ thuật của hệ thống.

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

Trong đề tài, xử lý đa phương thức gồm ba bước. Trước hết, hệ thống tiếp nhận nhiều loại tệp. Tiếp theo, ảnh và bảng được lưu với cấu trúc riêng thay vì chỉ chuyển thành văn bản. Cuối cùng, hệ thống truy hồi và đưa bằng chứng phù hợp vào câu trả lời. Chỉ tiếp nhận được nhiều định dạng chưa đủ để gọi là truy hồi đa phương thức.

CLIP học biểu diễn liên kết ảnh–văn bản để hỗ trợ đối sánh chéo phương thức [7]. Hệ thống sử dụng bộ mã hóa CLIP đã huấn luyện cho ảnh và câu truy vấn. Bảng được lưu dưới dạng tài sản có cấu trúc, có chỉ mục riêng và vị trí sheet, ô hoặc trang; biểu diễn văn bản của bảng đồng thời phục vụ truy hồi từ vựng và vector.

MultiModalQA cung cấp bài toán hỏi đáp kết hợp văn bản, bảng và ảnh [3]. Nhóm sử dụng tập dữ liệu này để đánh giá khả năng tìm bằng chứng trong tập ứng viên của từng câu hỏi. Phạm vi đánh giá tập trung vào truy hồi; chất lượng sinh đáp án trên toàn kho học liệu được xem là một bài toán đánh giá riêng.

## 2.4. Tác tử, công cụ và mức tự chủ có ràng buộc

Một tác tử được xác định bởi mục tiêu, trạng thái quan sát, tập hành động hợp lệ và cơ chế lựa chọn bước tiếp theo. Công cụ thực hiện thao tác chuyên biệt theo hợp đồng đầu vào–đầu ra. Bốn vai trò của quy trình hỏi đáp là một cấu trúc nội bộ; Agent độc lập và thành viên Team có danh tính, cấu hình, phiên và vòng công cụ riêng. Do đó, không mô tả toàn bộ hệ thống như chỉ gồm bốn tác tử cố định.

ReAct là một hướng nghiên cứu kết hợp reasoning và hành động trong tương tác với môi trường [6]. Đề tài tiếp thu nhu cầu quan sát kết quả tool rồi điều chỉnh bước xử lý, nhưng không sao chép công thức huấn luyện hay công bố đã tái lập ReAct. quá trình vận hành chỉ lưu kế hoạch, hành động, bằng chứng và tóm tắt lý do có cấu trúc; không lưu hoặc công bố chuỗi suy nghĩ nội bộ.

Quyền tự chủ của tác tử được giới hạn bởi danh sách công cụ, kế hoạch có cấu trúc và chính sách của hệ thống. Bộ lập kế hoạch chỉ chọn trong các nhiệm vụ đã định nghĩa; ở cấu hình P3, hệ thống không tự viết mã, thêm công cụ hoặc mở rộng quyền. Người dùng và quản trị viên vẫn kiểm soát nguồn tài liệu, mô hình, không gian làm việc và các hành động cần phê duyệt.

## 2.5. Kiểm chứng, tự phản hồi và truy hồi sửa sai

Self-RAG nghiên cứu việc học cách lựa chọn truy hồi và tự phê bình bằng tín hiệu phản hồi của mô hình [4]. CRAG đánh giá chất lượng kết quả truy hồi để kích hoạt hành động sửa [5]. Đề tài vận dụng các nguyên tắc tự kiểm và truy hồi sửa sai ở tầng điều phối, thông qua những bước xử lý có ngân sách và tập hành động xác định.

Bộ kiểm chứng (Critic) nhận bản nháp cùng các đoạn bằng chứng, rồi phân loại từng nhận định thành dữ kiện, khuyến nghị, giới hạn hoặc mô tả quy trình. Nhận định về dữ kiện phải có nguồn phù hợp. Câu trả lời nêu “chưa đủ dữ liệu để xác định điểm yếu” được hiểu là giới hạn của thông tin hiện có, không phải khẳng định tài liệu không đề cập nội dung đó. Nhờ phân biệt này, hệ thống có thể giữ lại phần câu trả lời đã được nguồn hỗ trợ.

Critic có bốn lựa chọn: chấp nhận, yêu cầu sửa, truy hồi thêm hoặc từ chối. Bản trả lời sau khi sửa phải được kiểm tra lại. Khi hết ngân sách, quy trình dừng và chỉ công bố phần đã qua kiểm chứng; nếu không có phần nào đủ căn cứ, hệ thống từ chối trả lời.

## 2.6. Trạng thái người học và đề xuất hành động

Trạng thái người học là một ước lượng từ lịch sử quan sát, không phải nhãn đúng tuyệt đối về năng lực. Quiz được máy chủ chấm có xuất xứ khác với thẻ ghi nhớ do người dùng tự đánh giá. Các nguồn này cần giữ loại, thời điểm, trọng số và chủ đề. Bộ nhớ hội thoại đã được phê duyệt cũng không thay thế kết quả đánh giá có nguồn.

Hồ sơ người học sử dụng làm trơn Beta(1,1) để hạn chế ước lượng cực đoan khi số lượt làm bài còn ít. Cách tổng hợp này sử dụng điểm và số quan sát, chưa mô hình hóa quá trình chuyển trạng thái kiến thức như Bayesian Knowledge Tracing. Mô hình logistic trong thực nghiệm Cognitive Tutor đóng vai trò đối chứng cho chất lượng dự đoán từ lịch sử tương tác.

Quyết định gồm action, concept, thời lượng, priority, lý do và phương án thay thế. Chất lượng quyết định có nhiều tầng: hợp lệ về quyền và ngân sách; tuân thủ yêu cầu; được chuyên gia đánh giá phù hợp; và có tác động học tập đo được. Các phép đo hiện có mới cung cấp bằng chứng cho một phần các tầng đầu, chưa có cơ sở suy ra tầng hiệu quả giáo dục.

## 2.7. Tổng hợp nghiên cứu liên quan

Bảng 2.1. Vị trí của đề tài so với các hướng liên quan

| Hướng | Nội dung tham khảo | Điểm đề tài cần kiểm chứng thêm |
|---|---|---|
| RAG [1] | Ghép bộ nhớ truy hồi và mô hình sinh | Nguồn có ACL, định vị và kiểm từng nhận định |
| MuRAG [2] | Truy hồi tăng cường bằng ảnh và văn bản | Kết hợp provenance học liệu và quy trình học tập |
| MultiModalQA [3] | Hỏi đáp qua text/table/image | Đo retrieval và QA đúng scorer, tránh suy từ pilot |
| Self-RAG [4] | Truy hồi và tự phản hồi được học | Adaptation quá trình vận hành khác tái lập mô hình gốc |
| CRAG [5] | Kiểm chất lượng retrieval và sửa | Giới hạn phạm vi nguồn nội bộ và ngân sách |
| ReAct [6] | Liên kết hành động và quan sát | Tự chủ có registry/ACL, không có tool tùy ý |
| MAIN-RAG [9] | Nhiều Agent lọc tài liệu theo cơ chế thích ứng | Không thay bộ đánh giá paper bằng các cấu hình nội bộ |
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
| Magentic-One, 2024 [14] | Lead, sổ nhiệm vụ và chuyên gia | Bản chỉ đọc, chuyên gia riêng chạy tuần tự | Phối hợp và tổng hợp nhiệm vụ |

Các bản triển khai điều chỉnh phục vụ đối sánh cơ chế trong điều kiện nguồn và ngân sách chung, không nhận là tái lập checkpoint hoặc toàn bộ môi trường gốc. Self-RAG, CRAG và MAIN-RAG thuộc nghiên cứu liên quan. Thiết kế, dữ liệu và các kết quả định lượng của năm phương pháp được trình bày ở Chương 6.

### 2.7.2. Biểu diễn native, fusion và mất thông tin sau truy hồi

MuRAG kết nối bằng chứng ảnh và văn bản với mô hình sinh [2], còn MultiModalQA đặt ra các câu hỏi cần phối hợp văn bản, bảng và ảnh [3]. Hai hướng này cho thấy không thể xem OCR của ảnh hoặc chuỗi tên cột là toàn bộ thông tin đa phương thức. Trong TheDocAI, ảnh giữ liên kết tới tài sản ảnh; bảng giữ hàng, cột và locator; bản văn hỗ trợ tìm kiếm nhưng không thay thế tài sản gốc. Biểu diễn native vì vậy là hợp đồng dữ liệu xuyên suốt, không phải chỉ là khả năng tải nhiều định dạng.

BM25 dựa vào tín hiệu từ vựng [16]; vector văn bản hỗ trợ tương đồng ngữ nghĩa; CLIP hỗ trợ đối sánh ảnh–văn bản [7]. Không kênh nào thay thế hoàn toàn kênh khác. Tên mã, số hiệu và phủ định có thể bị mất trong biểu diễn ngữ nghĩa; ảnh gần nghĩa về thị giác có thể không chứa dữ kiện được hỏi; bảng đúng chủ đề có thể không có hàng cần thiết. RRF hợp nhất thứ hạng mà không cần coi các điểm gốc có cùng thang đo [15]. Tuy nhiên, phương pháp không biết một thứ hạng cao có thực sự mang bằng chứng trả lời hay không. Vì vậy, bật thêm kênh có thể gây nhiễu thay vì tăng chất lượng.

Một điểm tách biệt là thông tin bị mất sau khi đã truy hồi đúng. Nén câu văn có thể giữ câu mô tả chung nhưng bỏ trạng thái nút trên giao diện, dòng quyền bị từ chối hoặc điều kiện trong ô bảng. Phương án bảo toàn cấu trúc giữ các đơn vị này nguyên vẹn trong giới hạn ngữ cảnh cho phép. Mục 6.3 đánh giá riêng truy hồi nguồn và bảo toàn chi tiết; cải thiện ở tầng nén không được đổi tên thành cải thiện Recall@5.

### 2.7.3. Phối hợp tác tử và tiêu chí đánh giá điều phối

ReAct liên kết lựa chọn hành động với quan sát từ công cụ [6]. MM-ReAct mở rộng tương tác tới các bộ xử lý thị giác [13]. Magentic-One dùng tác tử điều phối để lập kế hoạch, theo dõi tiến độ và điều chỉnh công việc của các tác tử chuyên biệt [14]. Những hướng này giải quyết các miền nhiệm vụ và môi trường khác nhau; việc dùng tên vai trò tương tự không tạo thành tái lập tương đương bài gốc.

TheDocAI lựa chọn nhiệm vụ làm đơn vị phối hợp: mỗi nhiệm vụ có mục tiêu, người nhận, phụ thuộc, trạng thái và kết quả đã lưu. Một worker chỉ nhận việc đủ điều kiện và nhận việc độc quyền. Các worker có phiên riêng nhưng cùng chịu một ngân sách gốc. Mức tự chủ nằm ở lựa chọn hành động hợp lệ và tổ chức phần việc, không ở tự cấp quyền hoặc sinh công cụ tùy ý. Nhận định từ đồng đội phải giữ nguồn ban đầu và được kiểm lại; không biến lời trao đổi thành bằng chứng mới.

Phân tích MAST của Cemri và cộng sự phân biệt lỗi thiết kế hệ thống, lệch phối hợp giữa tác tử và lỗi kiểm tra nhiệm vụ [19]. Từ góc nhìn đánh giá của đề tài, cần ghi cả mục tiêu đạt được và nguyên nhân không hoàn tất: đầu ra hợp lệ về giao thức, đúng nội dung, đủ yêu cầu, có căn cứ và trong ngân sách là các điều kiện riêng. Ablation bỏ ngữ cảnh đồng đội chỉ đo ảnh hưởng của kênh phối hợp bị can thiệp; không đồng thời được dùng để kết luận về toàn bộ scheduler, Critic hoặc cơ chế song song.

### 2.7.4. Mô hình người học và đánh đổi của Beta

Trong adaptive hypermedia, mô hình mục tiêu, sở thích và kiến thức là đầu vào của quyết định thích ứng [18]. Do đó cá nhân hóa không chỉ là gọi người dùng bằng tên hoặc nhắc lại lịch sử chat. TheDocAI tách ba tầng: quan sát có xuất xứ; ước lượng trạng thái theo khái niệm; chính sách chọn hành động theo mục tiêu, thời gian và điều kiện thực thi.

BKT mô hình hóa trạng thái kiến thức tiềm ẩn, xác suất học và các sai lệch quan sát như đoán hoặc trượt [17]. Logistic học quan hệ giữa đặc trưng lịch sử và kết quả. SAKT dùng attention để chọn các tương tác quá khứ liên quan tới kỹ năng đang dự đoán [12]. Các phương pháp này cần đặc tả kỹ năng, chuỗi quan sát và quy trình ước lượng tham số hoặc huấn luyện phù hợp; chuyển sang sản phẩm cần đánh giá độ lệch miền và khả năng vận hành, không chỉ sao chép một điểm AUC.

Beta(1,1) được chọn làm cơ chế tổng hợp ban đầu vì cập nhật được từ ít quan sát, không cần huấn luyện mô hình chuỗi tại thời điểm sử dụng và giải thích được đóng góp của từng quan sát. Với điểm s_i trong [0,1] và trọng số w_i, công thức tổng hợp là m = (1 + Σ w_i s_i)/(2 + Σ w_i). Trong triển khai, confidence được lưu riêng; chỉ số này không phải xác suất học thành công đã hiệu chuẩn. Khi điểm có thể phân số và trọng số là heuristic, không đồng nhất công thức với một mô hình sinh dữ liệu Bernoulli đã được xác nhận.

Lựa chọn này là đánh đổi triển khai, không phải bằng chứng Beta dự đoán tốt hơn BKT, logistic hoặc SAKT. Brier và log loss ở mục 6.9 còn bất lợi so với một số đối chứng. Nghiên cứu về calibration cũng phân biệt xác suất đáng tin với việc xếp hạng tốt [21]. Vì vậy, cần kiểm riêng nhóm ít quan sát, độ lệch xác suất và trọng số nguồn trước khi dùng ước lượng như xác suất mastery. Báo cáo không công bố đã triển khai BKT hoặc SAKT trong quá trình vận hành.

### 2.7.5. Từ dự đoán đến bằng chứng hiệu quả giáo dục

Dự đoán đúng một tương tác lịch sử chưa cho biết hành động đề xuất giúp người học tiến bộ. Tương tự, một đề xuất hợp lệ về chủ đề và thời gian chưa được chuyên gia xác nhận là tối ưu sư phạm. Đánh giá cần phân biệt kiểm dữ liệu/luồng, chất lượng khuyến nghị và tác động của can thiệp. Các hướng dẫn của What Works Clearinghouse nhấn mạnh tiêu chuẩn thiết kế và báo cáo bằng chứng can thiệp giáo dục [20].

Với TheDocAI, phép đo tác động phù hợp cần người tham gia tự nguyện, bài trước–sau tương đương, thời lượng học kiểm soát, đối chứng và cách chấm độc lập; đánh giá ghi nhớ cần thêm phép đo sau một khoảng trễ. Đây là yêu cầu cho nghiên cứu tiếp theo, không phải kết quả đã thực hiện. Câu trả lời do trợ lý tự tạo, học có gợi ý hoặc tự chấm chỉ có giá trị kiểm luồng khi được gắn đúng loại dữ liệu.

## 2.8. Khoảng trống và định hướng tiếp cận

Vấn đề nhóm lựa chọn là quản lý sự chuyển tiếp giữa ba lớp: căn cứ trong học liệu, kết quả của các tác tử và trạng thái người học. Khi một thành viên đưa ra kết luận, hệ thống còn phải xác định kết luận dựa vào nguồn nào, nguồn còn hợp lệ không và phần việc đã thực sự hoàn tất chưa. Khi chuyển sang khuyến nghị học tập, hệ thống phải phân biệt thông tin đối thoại với quan sát được đánh giá, đồng thời xét dữ liệu có đủ để cá nhân hóa hay cần chẩn đoán trước. Đây là phạm vi bài toán mà phương án TheDocAI tập trung giải quyết, không phải tuyên bố rằng mọi nghiên cứu liên quan đều thiếu các cơ chế kiểm soát.

Định hướng tiếp cận là gắn mỗi chuyển tiếp với điều kiện kiểm tra: nguồn có định danh và phiên bản; nhiệm vụ có người nhận, trạng thái và ngân sách; hành động học có căn cứ và điều kiện thực thi. Chương 6 đánh giá truy hồi và loại bỏ kênh, hỏi đáp có kiểm soát, vai trò của Critic, dự đoán trạng thái và tuân thủ ràng buộc; các tình huống Agent và Team kiểm riêng khả năng vận hành tích hợp. Việc tách các phép đo giúp xác định cơ chế nào đã được hiện thực, lợi ích nào có số liệu hỗ trợ và kết luận nào cần nghiên cứu tiếp.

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
| Điều phối đa tác tử | Phân rã nhiệm vụ hợp lệ, gọi tool và quan sát kết quả | Plan, step, tool call và trạng thái run |
| Kiểm chứng | Kiểm factual claim, citation và chính sách | Verdict, hành động sửa/truy hồi thêm/từ chối |
| Cá nhân hóa | Đọc hồ sơ riêng, chẩn đoán hoặc xếp hạng hành động | Recommendation, lý do và alternatives |
| Human-in-the-loop | Chờ duyệt hành động theo chính sách | Approval và Job tạo đúng một lần khi được đồng ý |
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

Yêu cầu tiếp nhận nguồn bao gồm kiểm soát SSRF, kiểm tra lại đích chuyển hướng của URL, kiểm tra định dạng, dung lượng và chữ ký tệp. Thông tin xác thực được che trong phản hồi và tách khỏi dữ liệu dùng cho mô hình.

### 3.3.2. Tính nhất quán và khả năng phục hồi

Kết quả Chat cần liên kết đúng một nhánh hội thoại. Khi Edit thất bại, nhánh cũ không được bị thay hoặc tồn tại đồng thời với assistant lỗi mới. Message, citation và Agent Run terminal phải được phát hành cùng ranh giới giao dịch. Tác vụ học tập được stage trong Edit chỉ dispatch sau khi nhánh mới commit.

Quy trình nền có thể nhận tác vụ lặp hoặc bị gián đoạn khi tiến trình dừng. Thiết kế sử dụng quyền giữ xử lý có thời hạn, khóa chống lặp và điểm khôi phục để duy trì trạng thái nhất quán. Cơ chế phục hồi P3 áp dụng theo loại lượt chạy và số lần thử cho phép, với đơn vị khôi phục là bước xử lý thay vì từng token.

### 3.3.3. Hiệu năng và trải nghiệm

Yêu cầu đơn giản được phân tuyến sang đường xử lý ngắn nhằm giảm chi phí điều phối. Mỗi lượt chạy có giới hạn thời gian và tài nguyên. Trạng thái SSE thể hiện kết quả thực thi và kết quả kiểm chứng; giao diện phân biệt đang tải, rỗng, lỗi và dữ liệu đã lưu. Các thay đổi về tài khoản hoặc khóa API được đồng bộ với danh sách mô hình và thống kê liên quan.

Các chỉ số hiệu năng quan tâm gồm thời gian đến token đầu tiên, độ trễ p50/p95 và khả năng phục vụ đồng thời. Giới hạn thời gian cấu hình kiểm soát tài nguyên của từng lượt chạy; đánh giá tải lớn được bố trí trong các đánh giá vận hành mở rộng.

## 3.4. Các kịch bản nghiệp vụ trung tâm

### 3.4.1. Phân tích đa nguồn có yêu cầu cá nhân hóa

Người học chọn một số nguồn rồi yêu cầu đối chiếu khái niệm, dẫn chứng mâu thuẫn và đề xuất học tiếp trong một khoảng thời gian. Backend kiểm nguồn và quyền, phân tuyến Multi-Agent, lập plan và lấy bằng chứng. Nhánh learner chỉ được khởi chạy khi yêu cầu thực sự cần dữ liệu cá nhân. bản nháp phải phân biệt kết luận từ nguồn với đề xuất sắp xếp học. Critic kiểm lại từng nhận định trước khi lưu.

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

## 3.8. Chuỗi ca sử dụng trọng tâm

Báo cáo chính tập trung vào chuỗi nghiệp vụ kiểm tra được: học liệu → bằng chứng → kết quả tác tử → quan sát học tập → hành động có điều kiện. Phần này tập trung vào các ca sử dụng gắn trực tiếp với đóng góp; đặc tả thao tác hỗ trợ được quản lý trong hồ sơ kỹ thuật riêng.

| Giai đoạn | Đầu vào và thao tác | Đầu ra cần kiểm | Đóng góp |
|---|---|---|---|
| Tiếp nhận học liệu | Tệp/URL và quyền workspace; chuẩn hóa, trích cấu trúc, lập chỉ mục | Nguồn có phiên bản, trạng thái capability và locator; không coi upload thành công là index đã sẵn sàng | D1 |
| Hỏi đáp có nguồn | Câu hỏi, nguồn được chọn và cấu hình model; phân tuyến và truy hồi | Câu trả lời có trích dẫn mở được nguồn; phân biệt dữ kiện, thiếu căn cứ và lỗi thực thi | D1 |
| Agent độc lập | Mục tiêu, vai trò, skill và tool được cấp; vòng quan sát–hành động | Kết quả cùng nguồn và trạng thái trong ngân sách; không suy quyền từ prompt | D1, D2 |
| Team | Yêu cầu nhiều phần; trưởng nhóm tạo nhiệm vụ, worker nhận việc và đọc nguồn | Kết quả riêng đã lưu, trạng thái phụ thuộc và tổng hợp đúng phần việc thực có | D2 |
| Làm và chấm bài | Bài làm của người dùng; đáp án chuẩn và chấm tại máy chủ | Quan sát gắn đúng người, kỹ năng, bài và mức hỗ trợ; không nhận điểm client tự khai | D3 |
| Chọn bước học tiếp | Quan sát có nguồn, mục tiêu và thời gian | Hành động hợp lệ; thiếu dữ liệu thì chẩn đoán; hành động cần đồng ý phải qua duyệt | D3 |

Các chức năng danh tính, CRUD, quản trị và thông báo bảo đảm điều kiện vận hành của chuỗi trên. Chúng bảo đảm vận hành nhưng không được tính thành các đóng góp nghiên cứu độc lập.

# CHƯƠNG 4. KIẾN TRÚC VÀ PHƯƠNG PHÁP ĐỀ XUẤT

## 4.1. Kiến trúc tổng thể và ba trọng tâm

TheDocAI được tổ chức thành giao diện web, API, các bộ thực thi theo loại tương tác và các dịch vụ dùng chung. Giao diện React/TypeScript giao tiếp FastAPI qua HTTP và SSE. Các dịch vụ bằng chứng, ngữ cảnh, mô hình, ngân sách và kiểm quyền được tái sử dụng, trong khi dữ liệu của người dùng, hội thoại, Agent và trang Sổ tay được xác định theo phạm vi riêng.

Lớp thực thi có ba cấu trúc khác nhau. Chat có thể dùng trả lời trực tiếp, RAG hoặc quy trình nhiều bước. Agent riêng và nhóm dùng vòng lặp hành động của từng tác tử; nhóm bổ sung bảng nhiệm vụ và bộ lập lịch. Trợ lý Sổ tay dùng ngữ cảnh theo trang và luồng trao đổi, còn tác vụ tạo sản phẩm học tập có hàng đợi riêng. Dùng chung dịch vụ không có nghĩa mọi yêu cầu chạy cùng một đồ thị hoặc chia sẻ toàn bộ lịch sử.

Ba trọng tâm của đề tài được liên kết bằng thông tin có xuất xứ: học liệu đa phương thức cung cấp căn cứ; cơ chế tác tử thực hiện phân tích và phối hợp; hồ sơ học tập cung cấp quan sát cho đề xuất cá nhân. Kiểm chứng và công bố tạo ranh giới giữa kết quả trung gian với nội dung người dùng nhận được. Hạ tầng lưu trữ, hàng đợi và giao diện hỗ trợ chuỗi xử lý này nhưng không tự trở thành đóng góp thuật toán.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/738b287df4ca0098.png)

Hình 4.1. Kiến trúc tổng thể và các bộ thực thi của TheDocAI

Bảng 4.1. Hợp đồng phương pháp theo ba đóng góp

| Thành phần | Input → xử lý → output | Điều kiện / phép đánh giá |
|---|---|---|
| D1: học liệu và bằng chứng | Tệp/URL được cấp quyền → chuẩn hóa, index, truy hồi và giữ locator → Evidence có định danh/phiên bản | Không bỏ cấu trúc cần thiết; Recall/Hit và kiểm giữ chi tiết ở mục 6.3 |
| D1: kiểm chứng | Câu hỏi, bản nháp và Evidence → đánh giá claim, sửa có giới hạn và citation gate → trả lời đủ/từng phần hoặc từ chối | Citation không thay semantic support; QA và RAGTruth ở mục 6.5, 6.8 |
| D2: Agent | Mục tiêu, cấu hình và tool → chọn hành động, quan sát, kiểm budget → kết quả riêng có nguồn | Chỉ dùng hành động hợp lệ; quan sát tích hợp ở mục 6.6 |
| D2: Team | Mục tiêu nhiều phần → nhiệm vụ, phụ thuộc, claim, worker và lead → kết quả thành viên cùng tổng hợp | Một ngân sách root; không coi nhiệm vụ completed là toàn bộ yêu cầu đã đúng; mục 6.7 |
| D3: quyết định học | Quan sát và mục tiêu → ước lượng, kiểm độ tin cậy, xếp hành động → đề xuất/chẩn đoán và phê duyệt khi cần | Dự đoán khác tác động giáo dục; mục 6.9–6.10 |

## 4.2. Tiền xử lý và công bố chỉ mục đa phương thức

### 4.2.1. Tiếp nhận và chuẩn hóa nguồn

Nguồn được đưa vào bằng multipart, presigned upload hoặc URL được chấp nhận. Admission kiểm quyền, định dạng, kích thước và checksum. Worker tạo biểu diễn canonical schema v2 từ parser-native page/block; chỉ dùng Markdown fallback khi không có cấu trúc tốt hơn. Tệp gốc vẫn được giữ để đối chiếu.

Docling xử lý cấu trúc PDF số, DOCX, PPTX và XLSX. Ảnh hoặc trang scan dùng Tesseract Best theo ngôn ngữ, có PP-OCRv5 mobile fallback; PPStructureV3 là chế độ tùy chọn cho cấu trúc scan. Audio ưu tiên đường ASR cấu hình của user, sau đó local faster-whisper theo chính sách. Không dùng LLM để tự viết lại dữ kiện trong bước làm sạch.

Bảng 4.2. Phạm vi nguồn đầu vào và biểu diễn bằng chứng

| Nhóm nguồn | Định dạng tiếp nhận | Biểu diễn và định vị | Giới hạn |
|---|---|---|---|
| Tài liệu | pdf, docx, pptx, xlsx | Văn bản, bảng, ảnh; trang/slide/sheet/ô khi parser cung cấp | Chất lượng phụ thuộc cấu trúc; PDF scan cần OCR |
| Ảnh | jpg, jpeg, png, bmp, tif, tiff, webp, gif | Pixel, OCR và asset ảnh; vùng bao và neo chunk | Tiếp nhận ảnh không đồng nghĩa hiểu chuyển động GIF hoặc mọi kiểu TIFF |
| Văn bản/cấu trúc | txt, md, csv, json, rtf, odt, html, xhtml | Đoạn, mục, bảng hoặc dữ liệu chuẩn hóa | HTML/URL chịu kiểm soát truy cập; dữ kiện số và phủ định được giữ |
| Âm thanh | mp3, wav, ogg, oga, flac, m4a, aac, opus | Bản phiên âm và đoạn có mốc thời gian | Khai thác qua ASR, chưa có embedding waveform |
| Nguồn trực tuyến | URL nội dung và YouTube transcript | Văn bản, URL và thông tin xuất xứ | Transcript phụ thuộc khả năng cung cấp; không tải video đầu vào |
| Video mới | Không thuộc nhóm tiếp nhận hiện hành | Chỉ giữ đường tương thích cho dữ liệu cũ | Upload mới bị vô hiệu hóa |

Cấu hình tiếp nhận gồm 28 phần mở rộng, với giới hạn mặc định 50 MiB mỗi tệp. Kiểm định dạng và cấu trúc diễn ra trước công bố chỉ mục; khả năng nhận một phần mở rộng được phân biệt với độ chính xác trích xuất trên nội dung cụ thể. Quét tệp độc hại có ba chế độ disabled, optional và required, được lựa chọn theo cấu hình môi trường. Khi áp dụng required, lỗi kết nối bộ quét dẫn đến từ chối tiếp nhận; khả năng quét chỉ có hiệu lực khi dịch vụ được cấu hình và hoạt động.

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

Bảng 4.3. Cơ chế tiếp nhận và xác nhận học liệu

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

Bảng 4.4. Đầu ra chuẩn hóa và ví dụ định vị nguồn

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

Bảng 4.5. Hợp đồng Evidence và ý nghĩa kiểm chứng

| Thành phần | Dữ liệu | Mục đích |
|---|---|---|
| Identity | Evidence ID ổn định, content_hash | Khử trùng/replay và tham chiếu từ decision |
| Scope | user/workspace/document/version | Không trộn dữ liệu ngoài quyền |
| Content | Nội dung hoặc biểu diễn asset phù hợp | Cung cấp ngữ cảnh cho bản nháp/verification |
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

Bảng 4.6. Kênh truy hồi và loại tín hiệu xếp hạng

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

Trong công thức, rank_j(d) bắt đầu từ 1, w_j là trọng số của kênh j và 60 là hằng số làm mượt, không phải số lượng kết quả top-k. Giá trị mặc định trong source cho graph/vector/lexical lần lượt là 0,4/0,4/0,2; visual và table mỗi kênh 0,3 khi hoạt động. Đây là trọng số cấu hình, không phải chất lượng model đã được bộ đánh giá, cũng không bắt buộc tổng mọi trọng số bằng 1 khi số kênh thay đổi.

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

Bảng 4.7. Chín pattern và hành vi thực thi trong chế độ evidence-first

| Pattern | Vai trò | Hành vi trong source hiện hành |
|---|---|---|
| adaptive_rag | Phương án nền theo đặc trưng câu hỏi | Ghi độ sâu standard/deep, số bằng chứng và confidence của router; không tự mở một lượt truy hồi |
| corrective_rag | Nhận diện bằng chứng yếu | Đánh dấu weak_evidence và nhu cầu truy hồi bổ sung khi rỗng hoặc top score dưới 0,3; processor không tự thực hiện retry |
| self_rag | Định hướng tự kiểm | Trả verification_required và ghi việc kiểm sau sinh; không dùng reflection token của model Self-RAG gốc |
| corag | Chọn bằng chứng theo ngân sách | Ưu tiên score chia độ dài lũy thừa 0,2, chọn chunk trong ngân sách từ xấp xỉ của kế hoạch |
| semantic_highlight | Rút gọn đoạn dài | Chọn tối đa năm câu theo độ trùng token truy vấn và giữ thứ tự gốc; đây là heuristic lexical, không phải một model semantic mới |
| speculative_rag | Thông tin định hướng độ trễ | Ghi hint latency_optimized; không tạo nhiều bản nháp song song trong processor này |
| code_rag | Ưu tiên đoạn liên quan mã | Chọn tối đa tám chunk có marker mã hoặc token liên quan, sắp theo điểm có sẵn; không biên dịch hay chạy mã |
| coral | Ngữ cảnh hội thoại | Ghi tham chiếu đã được xử lý qua context; Chat có bước dùng lượt trước để làm rõ câu hỏi tiếp nối |
| reveal | Nhận diện bằng chứng đa phương thức | Ghi số bằng chứng và metadata; truy hồi pixel/bảng thực tế thuộc các dịch vụ modality, không được thực hiện trong processor |

Các tên pattern biểu thị sự vận dụng nguyên tắc trong kiến trúc, không đồng nghĩa tái lập toàn bộ thuật toán từ bài báo mang tên tương tự. Một số pattern tác động trực tiếp tới lựa chọn/rút gọn chunk; các pattern khác chỉ cung cấp cờ và metadata. Trong đường hiện hành, không suy rằng mọi cờ đều tự kích hoạt một bước mới: retry truy hồi nằm trong fallback ladder, còn kiểm chất lượng nằm ở giai đoạn sau sinh.

Khi hợp nhất kết quả processor, tập chunk được chọn và nội dung rút gọn được áp dụng lên bundle gốc; thông tin định vị vẫn giữ theo chunk. Nếu bước xử lý lỗi hoặc quá thời gian, Chat có thể giữ bằng chứng chưa sửa và ghi degraded. Đường legacy vẫn có cấu hình riêng với các service cũ; mô tả chín processor ở đây dành cho chế độ evidence_first mặc định, không khái quát mọi nhánh legacy.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8cc0d2f240e38bce.png)

Hình 4.7. Kế hoạch pattern và xử lý chung một tập bằng chứng ở Standard RAG

### 4.3.7. Phân biệt điểm nguồn, kiểm chứng và độ tin cậy

Bảng 4.8. Các loại điểm trong vòng đời câu trả lời

| Loại điểm | Thời điểm sử dụng | Không được suy ra |
|---|---|---|
| Cosine/FTS/graph/native | Tìm ứng viên theo từng kênh | Không phải xác suất nhận định đúng |
| RRF | Hợp nhất các danh sách thứ hạng | Không phải phần trăm chất lượng tài liệu |
| Rerank/relevance | Sắp và lọc nguồn trước prompt | Không thay kiểm chứng suy luận hoặc số học |
| Faithfulness/grounding/fact check | Kiểm câu trả lời Standard RAG sau sinh | Chỉ số proxy không tương đương kết quả bộ đánh giá hoặc nhãn chuyên gia |
| Composite confidence | Tổng hợp tín hiệu vận hành theo chính sách | Không phải xác suất đúng đã hiệu chuẩn trên mọi miền |
| Critic claim verdict | Kiểm nhận định và citation ở P1–P3 | Không bảo đảm không có false positive/false negative |
| Learner confidence/mastery | Quyết định có đủ quan sát cá nhân hay chưa | Không đồng nhất với điểm truy hồi hoặc chất lượng model |

ConfidenceScorer ở đường Standard RAG mặc định lấy 0,4 cho tín hiệu không bịa đặt, 0,3 cho relevance và 0,3 cho safety. Điểm nền còn chịu phạt fact check tối đa 0,15, cộng nhỏ khi grounding trên 0,8 và có thể phạt vượt latency budget tới 0,1; nếu caller truyền pattern confidence thì được phối hợp riêng. Giá trị cuối được giới hạn trong 0–1. Đây là công thức heuristic phục vụ trạng thái và chính sách, không thay phép đo precision/recall của bộ kiểm chứng.

Ở Standard RAG, kiểm secrets/PII trong khi stream là kiểm an toàn nhẹ. Hallucination, grounding và số liệu cần xem câu trả lời đầy đủ; khi faithfulness thấp, nhánh Hybrid có thể sửa bản nháp trên cùng bằng chứng với giới hạn thời gian rồi kiểm lại. Nó không tự trở thành vòng truy hồi mới chỉ vì tên bước là Self-RAG. Ở P3, Critic kiểm từng claim; retrieve_more hoặc revise là hành động có ngân sách trước chốt công bố full, partial hoặc refused.

## 4.4. Phân tuyến thực thi và chính sách Chat

Chat là điểm tương tác thống nhất, tiếp nhận câu hỏi, lựa chọn học liệu, mô hình và ảnh đính kèm. Máy chủ xác thực phiên, kiểm quyền không gian làm việc và hội thoại, sau đó giành quyền xử lý lượt ghi. Cơ chế chống trùng bảo vệ thao tác gửi lại do mạng, còn khóa hội thoại ngăn hai thao tác gửi hoặc chỉnh sửa cùng thay đổi một nhánh tại cùng thời điểm.

Phân tuyến thực thi và lựa chọn mô hình là hai quyết định khác nhau. Bộ phân tuyến xác định yêu cầu cần hội thoại thông thường, truy hồi một bước hay quy trình nhiều bước. Bộ quản lý mô hình xác định nhà cung cấp, tài khoản và mô hình được phép gọi. Người dùng chọn một Agent hoặc một nhóm thì yêu cầu được chuyển đến bộ thực thi tác tử độc lập, thay vì ép đi qua đồ thị quy trình cố định của Chat.

Bảng 4.9. Các đường thực thi và trách nhiệm chính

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

### 4.4.1. Bốn vai trò xử lý trong quy trình hỏi đáp

Bốn vai trò dưới đây là các trách nhiệm logic của quy trình nhiều bước trong Chat. Chúng không phải danh sách cố định các thành viên trong nhóm do người dùng tạo. Agent riêng và Agent Team sử dụng bộ thực thi độc lập mô tả ở Mục 4.5–4.6; các dịch vụ bằng chứng và kiểm chứng được tái sử dụng theo quyền của từng tác tử.

#### 4.4.1.1. CoordinatorAgent

Tác tử điều phối tạo kế hoạch gồm loại tác vụ, quan hệ phụ thuộc, công cụ và giới hạn thực thi. Kế hoạch được xây dựng bằng logic có cấu trúc trên tập hành động cho phép. Sau khi thu thập đủ kết quả, tác tử sử dụng mô hình ngôn ngữ để soạn câu trả lời từ bằng chứng đã đánh số và quyết định học tập có cấu trúc.

#### 4.4.1.2. MultimodalEvidenceAgent

Tác tử bằng chứng chọn bộ chuyển đổi và công cụ theo mục tiêu, thu thập kết quả rồi chuẩn hóa thông tin xuất xứ. Khi có yêu cầu truy hồi bổ sung, truy vấn tập trung vào những nhận định còn thiếu căn cứ. Mỗi lời gọi công cụ tiếp tục chịu kiểm soát quyền tại bộ chuyển đổi tương ứng.

#### 4.4.1.3. LearningDecisionAgent

Tác tử quyết định học tập đọc hồ sơ, nhận diện nhu cầu cá nhân hóa và lựa chọn chẩn đoán hoặc xếp hạng hành động. Nhánh này được kích hoạt có điều kiện trong P2/P3 khi yêu cầu cần trạng thái người học. Đối với yêu cầu kết hợp học liệu và hồ sơ, lỗi thời gian ở nhánh cá nhân được ghi nhận riêng để giữ phần phân tích tài liệu hợp lệ. Với yêu cầu chỉ dựa vào hồ sơ, lỗi dữ liệu dẫn đến kết quả chưa đủ căn cứ.

#### 4.4.1.4. CriticVerificationAgent

Critic kiểm các atomic item, hợp đồng citation và learning decision chính sách. Kết quả phải parse theo typed VerificationResult; một verdict supported không có Evidence ID hợp lệ vẫn không đủ để phát hành. Nội dung khuyến nghị được gắn nhãn không thay cho một factual claim cần bằng chứng.

Bảng 4.10. Vai trò quyết định và giới hạn của các thành phần

| Thành phần | Quyết định trong quy trình | Phạm vi thực hiện |
|---|---|---|
| Coordinator | Lập kế hoạch, soạn và sửa câu trả lời | Tập hành động được đăng ký và cấp quyền |
| Evidence | Chọn công cụ/kênh, hợp nhất bằng chứng | Cung cấp dữ liệu cho bước sinh và kiểm chứng |
| Learning Decision | Chẩn đoán hoặc xếp hạng hành động | Quan sát đủ độ tin cậy và đúng chủ đề |
| Critic | Chấp nhận, sửa, truy hồi thêm hoặc từ chối | Nhận định, trích dẫn và chính sách quyết định |
| OCR/ASR/embedding/rerank/TTS | Xử lý chuyên biệt theo hợp đồng | Công cụ và dịch vụ được tác tử sử dụng |

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8dbea796f3463bc1.png)

Hình 4.9. Các lớp chọn lọc và hợp đồng dữ liệu của quy trình P0–P3

### 4.4.2. Typed DAG, scheduler và ngân sách

P0 kết hợp tác tử điều phối và bằng chứng với kiểm tra trích dẫn; P1 bổ sung Critic; P2 bổ sung quyết định học tập khi cần. P3 là bộ thực thi mặc định của nhánh đa tác tử, gồm đăng ký năng lực, kế hoạch có kiểu, lập lịch theo phụ thuộc và phục hồi có giới hạn. Bốn cấu hình này phục vụ khảo sát tác động của từng cơ chế trong kiến trúc đề xuất.

PlanValidator kiểm khóa step duy nhất, dependency tồn tại, chu trình, capability, tool được phép, risk, timeout và độ rộng song song. DagScheduler sử dụng các level đã xác thực; chỉ claim nhiệm vụ khi các dependency đã hoàn tất. Khi có learner độc lập, Evidence và Learner có thể chạy song song; bản nháp đợi cả hai nhánh hợp lệ; Critic chỉ chạy sau bản nháp.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/b25bc797c4ecfccb.png)

Hình 4.10. P3: xác thực kế hoạch và thu thập bằng chứng theo dependency

Ngân sách được tổng hợp từ cấu hình hệ thống và tham số yêu cầu trong miền hợp lệ. Cấu hình mặc định cho phép 8 bước, 1 lần lập lại kế hoạch, 8 lần gọi công cụ, 64.000 token đầu vào, 10.000 token đầu ra và thời hạn 240 giây. Ngân sách áp dụng cho từng lượt chạy được lưu cùng thông tin thực thi để theo dõi mức tiêu thụ.

Mỗi lần bản nháp, verify hoặc tool cần trừ vào ngân sách chung. Có tool timeout, deadline toàn run và giới hạn retry. Tối ưu chạy song song chỉ áp dụng ở bước độc lập; không chạy Critic song song với một bản nháp chưa hoàn tất rồi dùng verdict cũ cho nội dung mới.

## 4.5. Vòng thực thi Agent độc lập

### 4.5.1. Danh tính, cấu hình và phiên thực thi

Agent riêng là trợ lý có định danh, chỉ dẫn, mô hình, kỹ năng, quyền công cụ và bộ nhớ theo phạm vi. Cấu hình được quản lý theo phiên bản. Khi nhận yêu cầu, máy chủ xác định phiên bản áp dụng cùng danh sách nguồn có quyền, thay vì cho phép mô hình tự khai báo quyền từ nội dung hội thoại. Thay đổi cấu hình hoặc tư cách thành viên trong lúc chạy được phát hiện trước các hành động tiếp theo và trước khi công bố.

Một lượt yêu cầu có bản ghi thực thi gốc. Mỗi tác tử tham gia có bản ghi hoạt động riêng, gắn với lượt gốc nhưng không dùng chung đối tượng lịch sử có thể bị ghi đồng thời. Đối với Agent riêng, chính tác tử nhận yêu cầu quyết định công cụ nào cần gọi; không có trưởng nhóm đứng trước quyết định từng thao tác. Khi hoạt động trong nhóm, tác tử giữ danh tính và quyền của mình, đồng thời nhận mục tiêu công việc được giao.

Kỹ năng là nội dung hướng dẫn phương pháp: cách phân tích, khuôn đầu ra và tiêu chí tự kiểm. Kỹ năng không cấp thêm quyền công cụ. Một hướng dẫn yêu cầu đọc tệp không thể làm tác tử đọc được tệp ngoài phạm vi; tên công cụ xuất hiện trong lời nhắc cũng không tạo quyền thực thi. Ranh giới này cho phép tái sử dụng kỹ năng mà không đồng nhất chỉ dẫn với cơ chế bảo mật.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/1cd3c8b61818d0ea.png)

Hình 4.11. Vòng lặp độc lập của Agent riêng

### 4.5.2. Một chu kỳ lựa chọn hành động

Ở đầu chu kỳ, tác tử nhận nhiệm vụ, mục tiêu gốc, ngữ cảnh hợp lệ, kết quả công cụ trước đó và hạn mức còn lại. Mô hình trả về một hành động có cấu trúc. Bộ thực thi kiểm tra loại hành động, tham số và quyền; chỉ hành động hợp lệ mới được chuyển đến công cụ. Kết quả công cụ được chuẩn hóa và bổ sung vào lịch sử riêng, sau đó tác tử quyết định bước tiếp theo.

Một chu kỳ điển hình gồm đọc yêu cầu, tìm nguồn, đọc đoạn trích hoặc ảnh cần thiết, kiểm tra thông tin còn thiếu và soạn kết quả. Mô hình có thể kết thúc sớm khi đủ dữ liệu hoặc hỏi làm rõ khi đầu vào chưa xác định. Hệ thống không yêu cầu mọi tác tử phải gọi mọi công cụ hay phải dùng hết số bước cho phép. Lựa chọn hành động là động, nhưng tập hành động và điều kiện phát hành do máy chủ kiểm soát.

Các công cụ đọc nguồn trả về bằng chứng có xuất xứ. Công cụ tạo sản phẩm có quy trình chuẩn bị, kiểm tra và lưu riêng. Kết quả công cụ lỗi được giữ như trạng thái cần xử lý, không tự biến thành bằng chứng cho câu trả lời. Khi hết thời gian, token hoặc quyền bị thu hồi, vòng lặp dừng theo trạng thái tương ứng.

### 4.5.3. Thuật toán thực thi và điều kiện dừng

Đầu vào của một lượt gồm định danh chủ yêu cầu, workspace/room, Agent, mục tiêu, nguồn được cấp, skill/tool và budget. Đầu ra là kết quả có nguồn kèm trạng thái, hoặc trạng thái chờ/từ chối/lỗi có phạm vi; không chỉ là một chuỗi văn bản do model sinh. Vòng điều khiển dưới đây mô tả trách nhiệm của quá trình vận hành, không phải chuỗi suy nghĩ nội bộ của model.

| Bước | Điều kiện và xử lý | Trạng thái/đầu ra |
|---|---|---|
| 1. Tiếp nhận | Xác thực, kiểm room/actor/nguồn, giữ khóa lượt và nạp phiên đúng tác nhân | Tạo lượt với phạm vi và ngân sách gốc |
| 2. Quan sát | Chọn ngữ cảnh nhiệm vụ, lịch sử đúng phiên, skill đã cấp và kết quả tool hiện có | Prompt có giới hạn; trao đổi/bộ nhớ không tự thành Evidence |
| 3. Chọn hành động | Gọi model trong phần budget còn lại; phân tích action theo schema | Chỉ chấp nhận hành động đăng ký và hợp lệ với quyền hiện hành |
| 4. Thi hành | Đọc skill, tìm/đọc nguồn hoặc tool được cấp; kiểm deadline/idempotency khi cần | Kết quả tool được lưu và trở lại ngữ cảnh cho vòng sau |
| 5. Hoàn tất | Với finish, kiểm đúng cấu trúc, bằng chứng và điều kiện công bố | Lưu kết quả/nguồn/trạng thái trước khi phát sự kiện công khai |
| 6. Không thể tiếp tục | Hết budget, bị Stop, nguồn không đủ hoặc cần người dùng quyết định | Không nhận là hoàn thành toàn bộ; lưu trạng thái phù hợp, không tự cấp lượt mới |

Mỗi bước tiêu ngân sách tích lũy; đọc lại tool hoặc đổi hành động không cấp lại trần ban đầu. Vòng có thể kết thúc sớm khi đáp ứng điều kiện, hoặc chuyển trạng thái chờ khi cần làm rõ/phê duyệt. Phần nhóm thiết kế là ràng buộc hành động với quyền, trạng thái, ngân sách và điều kiện công bố; chất lượng lựa chọn hành động vẫn phụ thuộc model và Evidence. Quan sát và đối sánh tương ứng nằm ở mục 6.6–6.7.

## 4.6. Điều phối nhóm tác tử theo trạng thái nhiệm vụ

### 4.6.1. Trưởng nhóm nhận yêu cầu và lập công việc

Trong hội thoại nhóm thông thường, trưởng nhóm nhận yêu cầu trước. Nó xác định mục tiêu, các phần việc cần thực hiện và đầu ra mong đợi. Trưởng nhóm có thể tự đọc nguồn để làm rõ nhiệm vụ, trả lời trực tiếp nếu không cần chia việc hoặc tạo nhiều công việc. Nếu người dùng chỉ đích danh thành viên hợp lệ, thành viên đó có thể nhận yêu cầu trực tiếp; không phải mọi tin nhắn đều bắt buộc mở đầu bằng một kế hoạch phân công của trưởng nhóm.

Một công việc chứa khóa nhận diện, tiêu đề, mô tả nhiệm vụ, đầu ra mong đợi, người nhận và các công việc phụ thuộc. Khi nhận kế hoạch, máy chủ kiểm tra khóa trùng, người nhận không hợp lệ, phụ thuộc không tồn tại, chu trình và giới hạn giao việc. Kế hoạch không hợp lệ bị từ chối trước khi khởi động thành viên. Các yêu cầu mô tả chung trong văn bản không thay thế bản ghi công việc có cấu trúc.

Ví dụ, yêu cầu phân tích đặc tả thư viện có thể được tách thành ba việc: chuyên viên yêu cầu xác định quy tắc mượn; chuyên viên dữ liệu đối chiếu quan hệ bản sao và phiếu mượn; người kiểm tra đánh giá các trường hợp biên sau khi nhận hai kết quả trước. Ví dụ này mô tả cấu trúc phân công, không hàm ý ba việc luôn hoàn thành trong mọi ngân sách.

### 4.6.2. Bảng nhiệm vụ chung và cơ chế lập lịch

Bảng nhiệm vụ là trạng thái nghiệp vụ dùng chung. Một công việc có thể chờ, đang thực hiện, hoàn tất, lỗi hoặc được hoãn theo vòng đời lượt chạy. Mỗi lần nhận việc tạo một lần thực hiện, gắn tác tử, thời hạn và quyền giữ xử lý. Cơ sở dữ liệu bảo vệ điều kiện một công việc chỉ có tối đa một lần thực hiện đang hoạt động.

Bộ lập lịch chỉ giao công việc khi các phụ thuộc đã hoàn tất, thành viên phù hợp đang rảnh và ngân sách đủ. Một thành viên không đồng thời nhận hai công việc. Việc chỉ định người nhận khiến công việc phải chờ đúng thành viên; việc không chỉ định cho phép bộ lập lịch chọn thành viên rảnh phù hợp. Số nhánh đồng thời không cố định là hai và cũng không mặc nhiên bằng toàn bộ số thành viên.

Khi một công việc hoàn tất, các phụ thuộc đủ điều kiện có thể được mở ngay, không phải đợi mọi công việc cùng đợt kết thúc. Cách lập lịch theo kết quả đến trước làm giảm hàng rào chờ không cần thiết. Nó vẫn chịu giới hạn số lần giao việc và ngân sách chung; không tạo một chuỗi tác tử nền không có điểm dừng.

Bảng 4.11. Minh họa thứ tự công việc có phụ thuộc

| Thời điểm logic | Trưởng nhóm | Thành viên phân tích | Thành viên dữ liệu | Bộ lập lịch |
|---|---|---|---|---|
| Bắt đầu | Xác định mục tiêu và tạo công việc | Chưa nhận | Chưa nhận | Kiểm kế hoạch và hạn mức |
| Hai việc độc lập sẵn sàng | Theo dõi hoặc đọc nguồn cần thiết | Phân tích quy tắc | Đối chiếu mô hình dữ liệu | Nhận quyền thực hiện riêng |
| Việc phân tích hoàn tất | Nhận kết quả công khai | Có thể nhận việc tiếp | Tiếp tục công việc đang giữ | Mở phụ thuộc đã đủ điều kiện |
| Các kết quả cần thiết đã có | Kiểm thiếu sót và tổng hợp | Trả kết quả được giao | Trả kết quả được giao | Không còn công việc bắt buộc đang chạy |
| Kết thúc | Công bố đáp án hoặc giới hạn rõ ràng | Không tự phát sinh lượt mới | Không tự phát sinh lượt mới | Đóng trạng thái theo kết quả thực |

### 4.6.3. Thành viên tự thực hiện và trả kết quả

Mỗi thành viên chạy vòng lặp công cụ của chính mình. Nó đọc nhiệm vụ, kết quả phụ thuộc đã công bố, các nguồn được phép và thông điệp liên quan, rồi tự chọn cách thực hiện. Trưởng nhóm không cần duyệt từng truy vấn hoặc từng đoạn đọc của thành viên. Mức độc lập này khác việc trưởng nhóm gọi một công cụ và tự soạn mọi vai trò trong cùng câu trả lời.

Kết quả được gắn đúng công việc và danh tính người thực hiện. Bằng chứng và trích dẫn tiếp tục qua chính sách kiểm tra; phản hồi không được xem là kết quả của công việc khác chỉ vì nội dung gần giống. Bản ghi kết quả, trạng thái hoàn tất và sự kiện công khai được lưu theo ranh giới giao dịch. Phụ thuộc không được mở từ một thông báo tiến trình đơn thuần.

Thành viên chỉ trả phần việc được giao, các căn cứ và giới hạn liên quan. Nó không tự tạo nhóm con hoặc phân việc tiếp cho một cây tác tử mới. Các tác tử có thể hỏi hoặc cung cấp thông tin cho nhau qua hộp thư công khai; mỗi thông điệp có người gửi và người nhận xác định. Cú pháp nhắc tên giúp người dùng theo dõi giao tiếp, không cấp quyền truy cập dữ liệu của người được nhắc.

### 4.6.4. Phạm vi chia sẻ và bộ nhớ

Ngữ cảnh nhóm gồm yêu cầu công khai, phân công, kết quả đã công bố và trao đổi cùng hội thoại. Lịch sử hành động riêng, tham số công cụ riêng và bộ nhớ cá nhân của thành viên không tự động được hợp nhất. Quyền đọc học liệu tiếp tục được kiểm theo người dùng và tác tử đang thực thi; nhóm không tạo phép hợp mọi quyền của các thành viên.

Bộ nhớ nhóm lưu các nội dung được xác nhận trong phạm vi nhóm; bộ nhớ Agent riêng thuộc phạm vi tác tử tương ứng. Các thao tác thêm hoặc hợp nhất ký ức cần điều kiện xác nhận và có lịch sử thay đổi. Tóm tắt hội thoại, ký ức và kết quả công khai hỗ trợ tiếp nối, nhưng dữ kiện factual vẫn phải được đối chiếu bằng chứng còn hiệu lực khi yêu cầu đòi hỏi nguồn.

### 4.6.5. Ngân sách chung và tổng hợp của trưởng nhóm

Lượt gốc có ngân sách chung, mặc định 64.000 token đầu vào, 10.000 token đầu ra, tám bước, tám lần gọi công cụ và thời hạn 240 giây. Các giới hạn có thể được ràng buộc thêm theo yêu cầu và cấu hình hợp lệ. Từng thành viên nhận phần dự trù riêng; phần đã dành cho thành viên khác không được cấp lại. Chi phí đọc nguồn, chọn hành động và kiểm chứng đều được tính, không chỉ chi phí sinh đáp án cuối.

Trước khi khởi động thành viên, bộ lập lịch dự trù kích thước ngữ cảnh và giữ phần ngân sách cho trưởng nhóm tổng hợp. Khi công việc kết thúc, phần chưa sử dụng được đối chiếu và hoàn lại trong lượt chung. Tuy vậy, số liệu sử dụng thực tế của nhà cung cấp có thể khác ước lượng; cơ chế dự trù không bảo đảm mọi kế hoạch dài đều hoàn thành.

Trưởng nhóm nhận kết quả đã được kiểm tra, xem phần còn thiếu và tổng hợp theo mục tiêu ban đầu. Nó không cần làm lại từng công việc của thành viên, nhưng vẫn chịu trách nhiệm về tính nhất quán của bản tổng hợp và việc nêu giới hạn. Không được công bố một đáp án hoàn tất trong khi các công việc bắt buộc còn chờ hoặc đang chạy. Nếu ngân sách không đủ, hệ thống phân biệt bàn giao phần đã có với hoàn tất toàn bộ yêu cầu.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/0469317fe22816f2.png)

Hình 4.12. Phân công, thực thi độc lập và tổng hợp của nhóm Agent

### 4.6.6. Cách quan sát nhiệm vụ trên giao diện

Tab Nhiệm vụ nằm trong hồ sơ nhóm. Người dùng chọn lượt yêu cầu để xem mục tiêu, người điều phối, các phân công, người nhận, phụ thuộc, tiến trình và kết quả. Dữ liệu được dựng từ trạng thái cùng các thông điệp công khai đã lưu, không phải bản mô tả riêng do giao diện suy đoán.

Trạng thái lịch sử phải phản ánh kết thúc thực tế: công việc đã hoàn tất không tiếp tục hiển thị như đang chạy; yêu cầu hết ngân sách được đánh dấu cần tiếp tục thay vì đã trả lời. Kết quả từng công việc và đáp án chung là hai cấp quan sát khác nhau. Việc một tác tử trả được nội dung không đủ để xem toàn bộ lượt nhóm đã thành công.

### 4.6.7. Thuật toán lập lịch và tổng hợp đầu-cuối

Đầu vào của Team là một yêu cầu gốc cùng trưởng nhóm, tập thành viên và quyền/nguồn/tool của từng người. Nhóm trả về kết quả từng thành viên và bản tổng hợp; một nhiệm vụ thành công không đồng nghĩa yêu cầu gốc đã được trả lời đủ. Scheduler quản lý trạng thái công việc, còn nội dung nhiệm vụ và các hành động trong phạm vi hợp lệ do các tác tử lựa chọn.

| Bước | Điều kiện chạy | Hành vi và đầu ra |
|---|---|---|
| 1. Lập việc | Người gọi đúng trưởng nhóm; đề nghị nhiệm vụ hợp lệ | Tạo nhiệm vụ có key, mục tiêu, đầu ra kỳ vọng, thành viên và depends_on; kiểm cấu trúc phụ thuộc |
| 2. Chọn nhiệm vụ sẵn sàng | Phụ thuộc đã hoàn tất; người nhận không bận; còn thời gian và tài nguyên | Chỉ chọn phần việc đủ điều kiện; phụ thuộc thất bại không được coi là hoàn tất |
| 3. Dự trù và claim | Ngân sách root đủ cho worker và phần tổng hợp/kiểm chứng sau đó | Cấp lease không chồng nhau, claim độc quyền và tạo phiên riêng; thiếu tài nguyên thì deferred |
| 4. Thực thi worker | Claim còn hợp lệ; tool/nguồn đúng phạm vi | Worker đọc skill và nguồn của nhiệm vụ, trả lời qua kiểm chứng; lỗi một worker có trạng thái riêng |
| 5. Nhận kết quả | Có worker hoặc sự kiện hoàn tất trước | Chờ theo FIRST_COMPLETED; lưu kết quả/nhiệm vụ và phát phản hồi đúng thành viên; giải phóng phần lease chưa dùng |
| 6. Đánh thức/lập lịch tiếp | Có thông tin mới hoặc nhiệm vụ mới đủ phụ thuộc; còn budget | Đánh thức thành viên có địa chỉ và công việc cụ thể; không phát sinh toàn bộ Team sau mọi tin nhắn |
| 7. Tổng hợp | Lead đã nhận kết quả hoặc nhận biết phần chưa xong | Tổng hợp từ kết quả đã lưu, kiểm lại nguồn/citation; nêu phần thiếu, không suy kết quả từ nhiệm vụ chỉ mới xếp hàng |

Tính đồng thời được quyết định bởi công việc đủ phụ thuộc, thành viên sẵn sàng và ngân sách; không ấn định mọi lượt phải có đúng ba worker cùng chạy. Điều kiện này khác việc cộng ba ngân sách độc lập. Thuật toán giữ một ngân sách gốc, dành tài nguyên cho lead và không gia hạn deadline qua mỗi worker. Bằng chứng vận hành và giới hạn chất lượng được đối chiếu riêng ở mục 6.7.

## 4.7. Kiểm chứng và phát hành câu trả lời từng phần

Quy trình đánh số bằng chứng trước khi sinh bản nháp. Critic phân loại nhận định, kiểm nguồn và lựa chọn hành động tiếp theo. Với retrieve_more, tác tử thu thập bổ sung nguồn tập trung; với revise, tác tử điều phối sửa nội dung bằng bằng chứng hiện có. Bản nháp sau sửa được kiểm lại trong ngân sách còn lại. Khi hết ngân sách, hệ thống chuyển sang phát hành phần hợp lệ hoặc từ chối có phạm vi.

Một partial answer chỉ hợp lệ nếu các factual claim còn phát hành đều có căn cứ, citation khớp claim và cấu trúc câu trả lời không bị cắt hỏng. Hàng bảng không đủ bằng chứng được xử lý theo chính sách; không flatten một bảng cắt dở thành văn xuôi rồi coi là đầy đủ. Những phần không thể xác định cần được nói cụ thể: thiếu dữ liệu learner, thiếu nguồn thứ hai hoặc chưa có locator yêu cầu.

Nếu lần verification đầu tiên lỗi provider/parser, hệ thống fail-closed. Khi đã có một phần an toàn và lần tái kiểm sau lỗi kỹ thuật, quy trình có cơ chế khôi phục đúng bản nháp/evidence/verdict an toàn gần nhất trong điều kiện cho phép; không tùy tiện tái sử dụng verdict cho câu trả lời khác. Controlled refusal khác failed: một bên là không thể kết luận trong chính sách, bên kia là lỗi thực thi.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/8eefe038d6acb221.png)

Hình 4.13. Kiểm chứng claim, sửa có giới hạn và phát hành full/partial/refusal

## 4.8. Thuật toán quyết định học tập cá nhân

### 4.8.1. Nguồn quan sát và làm trơn hồ sơ

LearnerProfileService tổng hợp mastery và observation chuẩn hóa, đồng thời hỗ trợ dữ liệu quiz/flashcard cũ trong phạm vi người dùng và workspace. Những nguồn đã được chuẩn hóa chỉ được tính một lần. Quan sát quiz mới lưu đáp án và điểm máy chủ; flashcard giữ loại tín hiệu tự đánh giá để phân biệt xuất xứ.

Với n quan sát có điểm trung bình chuẩn hóa s̄, ước lượng làm trơn được tính như sau:

m = (n × s̄ + 1) / (n + 2)

Công thức sử dụng tiên nghiệm Beta(1,1), làm giảm ảnh hưởng của số quan sát ít. Giá trị này biểu diễn ước lượng trạng thái học từ điểm đã có; mức tin cậy và nguồn quan sát được giữ riêng để giải thích quyết định.

### 4.8.2. Điều kiện cá nhân hóa và xếp hạng

Chính sách xếp hạng hành động yêu cầu ít nhất hai quan sát có nguồn, độ tin cậy của khái niệm liên quan và toàn hồ sơ từ 0,4, đồng thời chủ đề phù hợp với mục tiêu. Khi chưa đủ điều kiện, hệ thống ưu tiên bài chẩn đoán thay vì khẳng định mức năng lực hoặc lập kế hoạch cá nhân hóa từ dữ liệu ít tin cậy. Các ngưỡng là tham số của chính sách quyết định, không phải xác suất bảo đảm hiệu quả học tập.

Trong các khái niệm hợp lệ, độ ưu tiên được tính theo công thức:

priority(c) = min(1, 0,65 × (1 − mastery_c) + 0,20 × (1 − confidence_c) + 0,15 × due_c)

due_c bằng 1 nếu đến hạn ôn, ngược lại bằng 0. Hành động ưu tiên review_flashcards khi đến hạn; nếu chưa đến hạn, mastery dưới 0,55 chọn review_concept, còn lại practice_quiz. Khó khăn được chia foundation/standard/advanced theo ngưỡng source. Khi người dùng yêu cầu rõ study plan, action kế hoạch được tạo với approval_required.

Thời lượng được chọn theo giới hạn nhỏ nhất giữa yêu cầu và mục tiêu, trong miền cho phép. Độ tin cậy quyết định kết hợp thông tin từ hồ sơ và khái niệm; lợi ích kỳ vọng được tính bằng hàm cấu hình. Các đại lượng này là chỉ số kinh nghiệm phục vụ xếp hạng và giải thích hành động.

### 4.8.3. Provenance của quyết định và phê duyệt

![Sơ đồ hoặc giao diện minh họa](assets/report_media/e995d63e962fd93d.png)

Hình 4.14. Vòng lặp từ quan sát học tập đến chẩn đoán hoặc quyết định được kiểm chứng

Định danh quiz và observation được giữ trong thông tin xuất xứ; danh sách evidence_ids của hành động tham chiếu các bằng chứng thuộc lượt chạy. Khi hợp nhất hoặc truy hồi bổ sung, bằng chứng cho quyết định được duy trì cùng bằng chứng học liệu. Critic kiểm tra các liên kết trước khi công bố đề xuất.

Sau khi kết quả vượt qua kiểm chứng, hệ thống lưu đồng bộ quyết định, đề xuất và yêu cầu phê duyệt. Chủ lượt chạy chấp thuận để tạo Study Job bằng khóa chống lặp; từ chối giữ nguyên trạng thái không tạo tác vụ. Trạng thái phê duyệt và tiến độ thực hiện kế hoạch được quản lý tách biệt.

### 4.8.4. Luồng từ bài làm đến đề xuất

| Bước | Input / điều kiện | Output |
|---|---|---|
| 1. Ghi nhận | Người học gửi bài; máy chủ chấm với đáp án/nguồn, xác định mức hỗ trợ | Observation đúng chủ sở hữu, khái niệm và xuất xứ; không nhận điểm client tự khai |
| 2. Tổng hợp | Đọc quan sát phù hợp và tránh đếm trùng nguồn | Ước lượng khái niệm, số quan sát và confidence tách biệt |
| 3. Kiểm điều kiện | Mục tiêu liên quan, dữ liệu đủ tin cậy, thời lượng và nguồn hành động hợp lệ | Chọn nhánh cá nhân hóa hoặc chẩn đoán; không ghép một khái niệm yếu không liên quan |
| 4. Xếp hạng | Khoảng trống, bất định và nhu cầu ôn trong giới hạn yêu cầu | Hành động chính, lựa chọn khác, lý do và thời lượng; điểm priority không phải hiệu quả giáo dục đã đo |
| 5. Kiểm chứng và duyệt | Căn cứ quyết định được kiểm; hành động cần đồng ý có approval còn hiệu lực | Đề xuất hợp lệ hoặc yêu cầu duyệt; chưa được phép thì không tạo tác dụng phụ |
| 6. Vòng tiếp theo | Người học thực hiện một hoạt động và có bài làm mới | Quan sát mới để cập nhật hồ sơ; không tự ghi tiến bộ chỉ vì đã sinh đề xuất |

SAKT không nằm trong chuỗi quá trình vận hành trên: nó là đối chứng dự đoán offline ở mục 6.9. Chấm được một bài và tạo được đề xuất kiểm được luồng hệ thống; muốn kết luận hành động giúp học tốt hơn cần một nghiên cứu can thiệp độc lập.

## 4.9. Bộ nhớ được xác nhận và phân biệt với learner state

Rolling summary giữ mạch hội thoại; Memori lưu fact, preferences và graph cá nhân. Extraction nền chỉ tạo pending fact, không đưa ứng viên chưa duyệt vào recall hoặc graph dùng cho sản phẩm. Khi người dùng chấp thuận mới tạo fact và enrichment. Sửa/xóa phải làm mất hiệu lực cache, kể cả conversation chung do người khác tạo.

Learner state được tạo từ quan sát đánh giá có nguồn; Memori có thể cung cấp mục tiêu/tùy chọn đã xác nhận nhưng không được tự thay một bài kiểm tra. Chat thống nhất kết hợp ngữ cảnh cá nhân với học liệu theo phạm vi của người gửi; lịch sử và bộ nhớ không tự trở thành bằng chứng đánh giá năng lực. Thiết kế này tránh đánh đồng “tôi nghĩ mình yếu toán” với một kết quả đo năng lực.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/3ea3171c81635bc3.png)

Hình 4.15. Bộ nhớ cá nhân: duyệt ứng viên, recall và đồng bộ graph

### 4.9.1. Các lớp ngữ cảnh và loại bộ nhớ

Bảng 4.12. Phân biệt các lớp ngữ cảnh của người sử dụng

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

Hình 4.16. Trích xuất, duyệt và làm giàu fact cá nhân từ hội thoại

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

Bảng 4.13. Vai trò bộ nhớ trong Chat thống nhất

| Thành phần | Ngữ cảnh được sử dụng | Ranh giới bằng chứng |
|---|---|---|
| Lịch sử và summary | Giữ mạch trao đổi, giải tham chiếu trong câu hỏi | Không xem câu trả lời cũ là bằng chứng mới |
| Approved Memori và graph cá nhân | Mục tiêu, tùy chọn và dữ kiện đã được người dùng xác nhận | Đúng user/workspace; không suy đoán mastery từ lời tự kể |
| Học liệu và learner state | Bổ sung bằng chứng cho câu hỏi và quyết định có liên quan | Giữ xuất xứ, locator, observation và độ tin cậy tương ứng |
| Edit/reprocess | Lịch sử trước USER đang sửa; bỏ ngữ cảnh từ nhánh tương lai cũ | Không đưa summary hoặc memory suy ra từ nhánh bị thay vào kết quả mới |

Ví dụ, người dùng cho biết muốn học mỗi tối 30 phút và ưu tiên ví dụ Python. Hệ thống có thể đề xuất hai ứng viên cần duyệt; sau khi duyệt, các fact hỗ trợ cách trình bày và ràng buộc thời gian cho câu hỏi sau. Chúng không đủ để kết luận người dùng yếu hồi quy tuyến tính. Kết luận về điểm yếu cần các quan sát học tập có nguồn và điều kiện confidence của LearningDecisionAgent.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/85e3cc88ccfa0ed2.png)

Hình 4.17. Recall bộ nhớ cá nhân, xếp hạng và quản lý cache trong Chat thống nhất

### 4.9.6. Trợ lý Sổ tay theo trang và theo đoạn

#### 4.9.6.1. Đơn vị ngữ cảnh của Sổ tay

Trợ lý Sổ tay hỗ trợ đọc, giải thích và tổng hợp trong lúc người dùng biên soạn ghi chú. Đơn vị tương tác là trang và luồng trao đổi thuộc trang. Máy chủ kiểm người sở hữu, không gian làm việc, định danh trang, phiên bản và mã nội dung. Lịch sử trợ lý không được nhập chung với hội thoại Chat hoặc với một trang khác chỉ vì cùng chủ đề.

Một trang có thể có nhiều luồng trao đổi. Luồng mặc định và các luồng bổ sung giúp tách các mục tiêu như giải thích khái niệm, đối chiếu nguồn hoặc biên soạn. Khi đổi trang hay luồng, giao diện tải đúng lịch sử đã lưu. Đọc lịch sử không phải yêu cầu sinh mới và không được tạo thêm chi phí mô hình chỉ để mở lại một câu trả lời.

#### 4.9.6.2. Nguồn, vùng chọn và neo nội dung

Người dùng có thể hỏi về nội dung trang, đoạn đang chọn hoặc các học liệu đã gắn. Đoạn bôi đen được gửi cùng thông tin neo để xác định chính xác phần đang bàn luận. Neo gồm ngữ cảnh đủ để kiểm trang và vị trí, thay vì chỉ giữ một chuỗi trích rời không biết xuất phát từ đâu. Khi nội dung đổi, hệ thống xác minh lại neo trước thao tác phụ thuộc vị trí.

Nội dung trang giúp hiểu câu hỏi nhưng không mặc nhiên trở thành nguồn học thuật độc lập. Với câu hỏi cần học liệu, trợ lý dùng dịch vụ truy hồi và kiểm bằng chứng chung. Các trích dẫn được lưu theo lượt trao đổi và giữ khả năng mở nguồn. Chế độ chỉ hỏi trang không được tự ý mở rộng sang toàn bộ kho hoặc ký ức riêng của người dùng.

#### 4.9.6.3. Sinh, lưu và thao tác với câu trả lời

Trợ lý tạo câu trả lời trong phạm vi trang, nguồn và mô hình được chọn. Cặp câu hỏi–đáp án được lưu với phiên bản luồng và thông tin bằng chứng. Khóa chống trùng bảo vệ thao tác gửi lại; cập nhật phiên bản có điều kiện ngăn hai thao tác ghi ghi đè nhau. Một yêu cầu thất bại không được lưu như cặp trao đổi đã hoàn tất.

Người dùng có thể sao chép, xuất hoặc chèn câu trả lời vào trang. Chèn là thao tác do người dùng chủ động, không phải quyền chỉnh sửa nền của trợ lý. Nếu trang đã thay đổi từ khi tạo đáp án, giao diện yêu cầu xác nhận theo nội dung hiện tại. Sản phẩm không cung cấp bảng đề xuất sửa nhiều bước như một điều kiện sử dụng bắt buộc.

Khả năng tạo tệp phục vụ xuất nội dung là thao tác theo yêu cầu. Kho tệp không thay thế cấu trúc trang hoặc nguồn học liệu. Quyền xem và tải tệp được kiểm theo người tạo, trang và nguồn liên quan; không cho phép truy cập chéo lịch sử của người khác.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/bc157a55d4b22f9b.png)

Hình 4.18. Phạm vi trang, bằng chứng và lịch sử của Trợ lý Sổ tay

## 4.10. Tính nguyên tử, outbox và recovery

Finalizer lưu thông điệp trả lời, trích dẫn, quyết định, phê duyệt, liên kết thông điệp kết quả và trạng thái kết thúc trong cùng giao dịch áp dụng. Sự kiện kết thúc phản ánh kết quả đã commit. Outbox quản lý thứ tự sự kiện theo lượt chạy, kết hợp thử lại và trạng thái dead-letter khi không thể phát thành công.

Send streaming, buffered Send và Edit dùng chung advisory lock theo conversation. Trong Edit, lịch sử được cắt trước USER đích; mọi nhánh cache/guardrail/sanitizer phải giữ semantics staging. Chỉ khi đủ điều kiện thành công mới cập nhật USER, xóa nhánh snapshot và công bố assistant mới. Study side effect cũng stage cùng transaction rồi dispatch sau commit.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/99386c01c8a05949.png)

Hình 4.19. Trình tự Chat P3 và ranh giới commit kết quả

Lượt P3 không phải Edit bị gián đoạn được đưa về resume_queued. Worker giành quyền xử lý bằng phép cập nhật có điều kiện và token sở hữu. Điểm khôi phục result_ready cho phép hoàn tất kết quả đã chuẩn bị; các giai đoạn sớm hơn được chạy lại với định danh chống lặp. Lượt Edit bị gián đoạn giữ nhánh hội thoại cũ. Lần thực thi ban đầu nằm trong vòng đời yêu cầu; worker phục hồi tiếp tục theo bước thay vì giữa dòng token.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/40d24c7803d60f67.png)

Hình 4.20. Thay thế nhánh hội thoại khi chỉnh sửa câu hỏi

![Sơ đồ hoặc giao diện minh họa](assets/report_media/a74680fd749ae12f.png)

Hình 4.21. Phục hồi lượt chạy P3 bằng quyền giữ xử lý và điểm khôi phục

![Sơ đồ hoặc giao diện minh họa](assets/report_media/1576ef90e1f6cb53.png)

Hình 4.22. Vòng đời quy trình P0–P3 và HumanApproval

### 4.10.1. Phân tuyến thực thi và lựa chọn mô hình tự động

Hệ thống có hai tầng lựa chọn tự động. Tầng phân tuyến thực thi chọn Fast, RAG hoặc Multi-Agent theo yêu cầu xử lý. Tầng lựa chọn mô hình xác định nguồn cung cấp và mô hình sinh nội dung. Bộ quản lý thử các nhà cung cấp theo thứ tự khả dụng; riêng CloudCode xếp hạng ứng viên theo loại tác vụ, nhóm năng lực, độ trễ và độ tin cậy.

Trước khi gọi, bộ chọn lọc ứng viên theo quyền, hạn mức, cửa sổ ngữ cảnh và tính năng. Quyền sử dụng mô hình được theo dõi riêng với tính hợp lệ của khóa. Khi chọn thủ công, Chat giữ đúng ánh xạ mô hình; việc chuyển tài khoản chỉ áp dụng cho cùng mô hình theo chính sách. Chuyển mô hình dự phòng chỉ diễn ra trước token nội dung đầu tiên.

Đối với sinh nội dung văn bản trong Study, mô hình được chọn thủ công được thử trước. Khi lỗi được nhận diện là hết hạn mức, giới hạn tốc độ hoặc mô hình không còn được hỗ trợ, dịch vụ cho phép một lần gọi lại qua Auto và ghi nhận mô hình thực tế đã sử dụng. Những lỗi khác được chuyển về trạng thái thất bại, không tự động đổi mô hình theo ngoại lệ này. Chính sách Study văn bản không thay đổi quy tắc giữ nguyên mô hình của Chat thủ công hoặc của tác vụ tạo ảnh chọn thủ công.

Độ phù hợp của ứng viên CloudCode được khởi tạo theo nhóm năng lực và tác vụ. Thành phần tốc độ sử dụng độ trễ trung bình của các lượt gọi thành công; thành phần chi phí hiện có giá trị chung cho các ứng viên CloudCode. Vì vậy, bộ chọn hiện tối ưu theo thông tin vận hành và cấu hình năng lực, chưa phải mô hình dự đoán chất lượng đã được huấn luyện. Các thí nghiệm so sánh sử dụng mô hình cố định.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/a72655466d40d331.png)

Hình 4.23. Lựa chọn mô hình thủ công, tự động và dự phòng

### 4.10.2. Hủy, chờ duyệt và phục hồi có giới hạn

#### 4.10.2.1. Dừng và chỉnh sửa câu hỏi

Dừng là yêu cầu hủy một lượt cụ thể. Máy chủ kiểm chủ thể, đặt dấu hủy và ngăn công bố kết quả đến muộn. Giao diện kết thúc trạng thái chờ theo xác nhận hoặc trạng thái đã lưu, không chỉ dựa vào việc đóng kết nối mạng. Khi lượt vừa hoàn tất trước yêu cầu dừng, hệ thống giữ kết quả đã commit thay vì xóa nó theo phản hồi chậm của trình duyệt.

Chỉnh sửa câu hỏi là thay thế một nhánh hội thoại có kiểm soát. Hệ thống xác định điểm cắt lịch sử, chuẩn bị nhánh mới và chỉ công bố thay thế khi điều kiện giao dịch thỏa mãn. Kết quả của nhánh cũ không được trộn vào nhánh mới. Tệp, trích dẫn và thao tác phát sinh phải giữ liên kết đúng với thông điệp sinh ra chúng.

#### 4.10.2.2. Duyệt hành động trước tác dụng phụ

Quyền công cụ và sự đồng ý thực hiện một hành động là hai điều kiện riêng. Một tác tử có quyền tạo sản phẩm học tập vẫn có thể phải dừng chờ người dùng duyệt hành động cụ thể. Yêu cầu duyệt khóa nội dung, tham số, mô hình, nguồn và phiên bản áp dụng; quyết định sau đó phải khớp với nội dung đã trình bày.

Chấp thuận một yêu cầu không mở mọi công cụ hoặc mọi hành động tương lai. Từ chối được áp dụng cho lượt gốc để tránh đổi tham số hoặc nhờ thành viên khác thực hiện lại cùng tác dụng phụ. Quyết định được xác thực bằng định danh, phiên bản và dấu chống lặp, không suy ra từ một câu trả lời văn bản có chữ đồng ý.

#### 4.10.2.3. Điểm chờ, thời hạn và phục hồi

Tác tử có thể lưu điểm chờ khi cần làm rõ và lượt đã ở trạng thái đủ điều kiện. Câu trả lời tiếp theo của người dùng được kiểm phạm vi, phiên bản và thời hạn trước khi nối lại tác tử với phần ngân sách còn lại. Không được xem mỗi lần tiếp tục là một lần cấp lại toàn bộ hạn mức.

Phục hồi sau gián đoạn là hữu hạn và có điều kiện. Kết quả đã commit được giữ; thao tác ghi không rõ đã thực hiện hay chưa không được tự phát lại. Với công việc đọc đủ điều kiện, máy chủ có thể tạo lần thực hiện mới theo quyền giữ xử lý và xác nhận cần thiết. Khi nguồn, quyền hoặc cấu hình thay đổi, điểm chờ cũ không còn được dùng như thể đầu vào vẫn giống trước.

Cơ chế lưu bền giúp tránh thất lạc trạng thái, nhưng không đồng nghĩa tác tử được tự động chạy nền vô thời hạn. Tác vụ Study có hàng đợi riêng sau khi giao dịch được chấp nhận; đó là vòng đời khác với nhóm tác tử đang trả lời một yêu cầu tương tác.

### 4.10.3. Trạng thái của Agent độc lập và nhóm

Sơ đồ trạng thái quy trình P0–P3 ở phần trước không bao quát actor quá trình vận hành. Agent độc lập có trạng thái chờ câu trả lời/phê duyệt và tiếp tục có điều kiện. Mỗi nhiệm vụ nhóm còn có attempt, lease và kết quả riêng; commit kết quả mới mở phụ thuộc. Chủ lượt xác nhận tiếp tục khi đủ điều kiện; không replay tác dụng phụ chưa rõ kết quả và không đồng nhất với auto-recovery của P3 non-edit.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/3bb2604303936daf.png)

Hình 4.24. Vòng đời Agent độc lập và nhóm

## 4.11. Dữ liệu hỗ trợ phương pháp

Thiết kế lưu trữ phục vụ các ranh giới bằng chứng, phiên thực thi, nhiệm vụ và trạng thái người học đã nêu ở các mục trước. Cơ sở dữ liệu không thay thế logic kiểm chứng; khóa ngoại hoặc giao dịch thành công chỉ xác nhận toàn vẹn dữ liệu, không xác nhận ý nghĩa của câu trả lời.

| Chuỗi dữ liệu | Vai trò trong phương pháp | Điều kiện toàn vẹn |
|---|---|---|
| Workspace → Document → phiên bản/chunk/tài sản | Giữ phạm vi nguồn và vị trí bằng chứng | Kiểm quyền hiện hành; trích dẫn phải gắn đơn vị nguồn còn hợp lệ |
| Conversation → Message → Citation/trace | Công bố đầu ra và nguồn theo đúng nhánh | Lưu câu trả lời, trích dẫn và trạng thái kết thúc nhất quán |
| Run → nhiệm vụ/attempt → kết quả/outbox | Nhận việc độc quyền, lưu trước khi phát sự kiện | Không trùng claim; không báo hoàn tất trước khi có kết quả hợp lệ |
| Observation → mastery/profile → recommendation/approval | Tách quan sát, ước lượng và hành động | Đúng chủ sở hữu và xuất xứ; duyệt còn hiệu lực trước tác dụng phụ |

Các ERD theo miền, thuộc tính, khóa, quan hệ và quy tắc vòng đời được quản lý trong hồ sơ thiết kế dữ liệu riêng. Mục 4.11.1 trình bày ranh giới PostgreSQL, kho đối tượng và các chỉ mục; đây là các biểu diễn phục vụ cùng nguồn có quản lý, không phải những kho nguồn tự cấp quyền.

### 4.11.1. Dữ liệu và ranh giới lưu trữ

PostgreSQL là nguồn chuẩn cho quyền, trạng thái nghiệp vụ, phiên bản, run, nhiệm vụ và kết quả. MinIO giữ bytes và sản phẩm; Neo4j/LightRAG phục vụ đồ thị; Redis giữ cache và các hàng đợi riêng. Không có giao dịch phân tán nguyên tử qua ba kho. Việc công bố dùng phiên bản, fence, idempotency, outbox và kiểm lại provenance, không coi enqueue là đã hoàn tất.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/cab5fe91fc62afb4.png)

Hình 4.25. Dữ liệu và ranh giới lưu trữ

## 4.12. Đặc điểm phương pháp và giới hạn nội tại

Phương pháp đề xuất kết hợp evidence contract, selective orchestration, kiểm chứng và decision chính sách trong cùng một đường kiểm soát. Điểm mạnh kỹ thuật là truy vết và giới hạn hành động. Giới hạn nội tại là dependency vào chất lượng retrieval, verdict của model kiểm chứng và chất lượng quan sát learner. Một vòng kiểm tra thứ hai không thể tự tạo bằng chứng mà corpus không có.

Kiến trúc cung cấp cơ sở tích hợp và quan sát các thành phần. Chương 6 đánh giá những nhiệm vụ đã có dữ liệu, đồng thời phân biệt kết quả thực nghiệm với chức năng mới chỉ được kiểm ở mức hợp đồng phần mềm.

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

Trong cấu hình Docker Compose, thư mục `server` trên máy chạy được gắn vào `/app` của backend và các tiến trình xử lý nền. Các dịch vụ này đọc trực tiếp mã nguồn trong thư mục dự án, phù hợp cho phát triển và kiểm tra. Khóa bí mật được lưu riêng, ngoài tài liệu công bố. Sơ đồ triển khai mô tả cách các dịch vụ kết nối; khả năng chịu tải và độ sẵn sàng ở quy mô lớn cần được đánh giá riêng.

### 5.2.1. Quản lý dữ liệu, sao lưu và phục hồi

PostgreSQL quản lý trạng thái nghiệp vụ và tham chiếu tài nguyên; MinIO giữ tệp và tài sản; Neo4j cung cấp chỉ mục đồ thị; Redis broker duy trì hàng đợi độc lập với cache. Phương án phục hồi cần giữ tính tương ứng giữa phiên bản dữ liệu quan hệ, đối tượng và chỉ mục được công bố. Migration được quản lý bằng Alembic; việc nâng cấp và quay lui được kiểm tra trên cơ sở dữ liệu thử.

Các tiêu chí khôi phục bao gồm khả năng đọc nguồn, truy hồi và mở sản phẩm học tập từ dữ liệu đã lưu. Thiết kế phân biệt mất cache với mất broker, lỗi lưu trữ với lỗi mô hình, đồng thời kiểm soát quyền giữ xử lý, tác vụ lặp và trạng thái sau phục hồi. Phạm vi đánh giá hiện tại chưa có số đo dài hạn đủ để kết luận mức sẵn sàng vận hành quy mô lớn.

### 5.2.2. Luồng dữ liệu và quyền riêng tư

Khi gọi mô hình ngoài, nội dung gửi đi phụ thuộc tác vụ: câu hỏi và lịch sử trong phạm vi, đoạn trích được chọn, ảnh phục vụ suy luận thị giác hoặc kịch bản phục vụ TTS. Thông tin xác thực được dùng tại lớp kết nối, tách khỏi nội dung sinh. Quan sát học tập, bộ nhớ và quyền truy cập mô hình được xử lý theo người dùng hiện hành, kể cả khi hội thoại thuộc workspace dùng chung.

Xóa một bản ghi nghiệp vụ cần đồng bộ tài nguyên liên quan và cache theo chính sách vòng đời. Các URL ký trước có thời hạn sử dụng riêng. Xuất toàn bộ dữ liệu cá nhân, chính sách retention tập trung và đánh giá tác động với người học nằm ngoài phạm vi đánh giá hiện tại; hệ thống không được xem là một giải pháp quản trị dữ liệu cá nhân đầy đủ.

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

## 5.9. API của chuỗi nghiệp vụ trọng tâm

Các nhóm API dưới đây minh họa ranh giới từ yêu cầu đến kết quả. Xác thực và quyền được thực thi tại backend; schema request hoặc lời nhắc của Agent không cấp thêm quyền. Danh mục endpoint, HTTP method và schema chi tiết được quản lý trong đặc tả API riêng.

| Nhóm API | Đầu vào chính | Xử lý và đầu ra |
|---|---|---|
| Học liệu và truy hồi | Workspace, tệp/URL, phiên bản, bộ lọc nguồn | Nhận và chuẩn hóa nguồn; truy hồi trả ID/locator và điểm, không trả chứng nhận phát biểu đúng |
| Chat stream | Câu hỏi, hội thoại, model, nguồn và chế độ thực thi | Kiểm quyền, chọn nhánh xử lý, phát sự kiện và công bố Message/citation theo giao dịch |
| Actor và Team | Danh tính Agent/nhóm, room, mục tiêu, tool/skill | Tạo lượt, nhiệm vụ/attempt và phản hồi đúng tác nhân; trạng thái chung tách với kết quả thành viên |
| Điều khiển và duyệt | Lượt/nhánh gốc, chủ sở hữu, revision và quyết định | Stop, tiếp tục có điều kiện hoặc duyệt; chặn tác dụng phụ đến muộn/sai phạm vi |
| Quiz và learner | Bài làm, khái niệm, nguồn quan sát, mục tiêu học | Máy chủ chấm; cập nhật trạng thái và chọn đề xuất; ghi rõ độ tin cậy và điều kiện thực thi |

Các mã HTTP và hợp đồng truyền sự kiện ở mục 5.10 được dùng để đọc kết quả thực thi. Một HTTP 200 hoặc trạng thái nhiệm vụ completed không thay thế đánh giá đúng/đủ nội dung ở Chương 6.

## 5.10. Kiến trúc và hợp đồng API

Router xác thực phiên, kiểm dữ liệu Pydantic và giới hạn tần suất; tầng dịch vụ tiếp tục kiểm workspace, owner, nguồn và revision. Các thao tác ghi dùng khóa hoặc idempotency theo hợp đồng tài nguyên, không chỉ dựa vào việc token JWT hợp lệ.

![Sơ đồ hoặc giao diện minh họa](assets/report_media/145a7c78c9a4b30b.png)

Hình 5.18. Kiến trúc và ranh giới API

Chat và Agent chia sẻ điểm vào hội thoại nhưng được dispatch theo snapshot capability; Sổ tay có page/thread riêng, Study dùng Job bền vững. Actor action như tạo nhiệm vụ hay gửi thông điệp là hợp đồng nội bộ quá trình vận hành, không được bịa thành endpoint REST. Với SSE, kết nối HTTP 200 không phải thành công nghiệp vụ: client đọc trạng thái terminal và đối chiếu SAVED/history. Ghi dữ liệu chuẩn trước khi dispatch tác vụ nền.

401/403 phản ánh xác thực hoặc quyền; 409 thường là xung đột writer/revision; 422 là dữ liệu sai; 429 là hạn mức. Mã lỗi cụ thể phụ thuộc endpoint. OpenAPI liệt kê schema khai báo, còn các điều kiện quyền và publication phải đọc cùng đặc tả dịch vụ. Các API proposal, research và ghi hành trình còn giữ tương thích không đồng nghĩa giao diện hiện tại có các chức năng đó.

# CHƯƠNG 6. THỰC NGHIỆM, KIỂM THỬ VÀ ĐÁNH GIÁ

## 6.1. Mục tiêu và câu hỏi đánh giá

Thực nghiệm đánh giá ba năng lực gắn với tên đề tài: phân tích học liệu đa phương thức, thực thi tác tử tự chủ và phối hợp nhóm, ra quyết định học tập cá nhân. Các phép đo được tổ chức theo thành phần và theo tình huống tích hợp. Không dùng số lượng tác tử hoặc số chức năng để thay thế bằng chứng về chất lượng đầu ra.

Bảng 6.1. Câu hỏi nghiên cứu và thiết kế đánh giá

| Câu hỏi | Nội dung cần quan sát | Dữ liệu và chỉ số |
|---|---|---|
| RQ1 | Ảnh/bảng native có cải thiện truy hồi so với văn bản, và thông tin cần thiết có được giữ tới bước sinh? | Đóng góp thứ nhất; mục 6.3: Recall và Hit trên MultiModalQA; phép thử giữ chi tiết được báo riêng. |
| RQ2 | Kiểm chứng có giảm nhận định không được hỗ trợ mà không từ chối quá mức? | Đóng góp thứ nhất; mục 6.5 và 6.8: so sánh cấu hình có và không có Critic, độ chính xác, độ bao phủ và số cảnh báo nhầm. Trích dẫn hợp lệ chưa đủ để kết luận nội dung đúng. |
| RQ3 | Điều phối theo nhiệm vụ hoàn tất yêu cầu nhiều bước thế nào trong ngân sách chung? | Đóng góp thứ hai; mục 6.6–6.7: đối sánh RAG, Agent và nhóm Agent theo trạng thái nhiệm vụ, đầu ra, lượng token và thời gian. |
| RQ4 | Trạng thái người học hỗ trợ quyết định phù hợp và cải thiện học tập so với lộ trình cố định thế nào? | Đóng góp thứ ba; mục 6.9–6.10: đánh giá dự đoán trạng thái, điều kiện chọn hành động và luồng kỹ thuật. Chưa có nghiên cứu đối chứng với người học nên chưa kết luận về hiệu quả học tập. |

Năm phương pháp nghiên cứu được lựa chọn gồm SAKT (2019) [12], RAG (2020) [1], ReAct (2023) [6], MM-ReAct (2023) [13] và Magentic-One (2024) [14]. Việc phân bổ này bao phủ mô hình trước năm 2020, ba phương pháp giai đoạn 2020-2024 và một phương pháp giai đoạn 2024-2025; năm 2024 chỉ được tính một lần trong nhóm được phân bổ. Các phương pháp không cùng nhiệm vụ được đối chiếu theo thành phần phù hợp, không xếp AUC của dự đoán học tập cạnh F1 của hỏi đáp để tạo một thứ hạng chung.

## 6.2. Dữ liệu và điều kiện thực nghiệm

Bảng 6.2. Dữ liệu sử dụng trong đánh giá

| Dữ liệu | Quy mô thực dùng | Mục đích và phạm vi |
|---|---|---|
| MultiModalQA [3] | 420 câu truy hồi; 140 câu QA; bảy nhóm | Tập development; nguồn ứng viên chính thức theo câu |
| RAGTruth [8] | 150 nguồn QA khác nhau; một phản hồi/nguồn | Phát hiện thông tin không được nguồn hỗ trợ ở mức phản hồi |
| Cognitive Tutor example [10] | 16.857 tương tác; 587 người; 12 kỹ năng | Dự đoán tương tác kế tiếp; không phải toàn bộ Cognitive Tutor |
| Tình huống quyết định | 32 tình huống; tám họ đặc tả | Dữ liệu phát triển nội bộ; đánh giá ràng buộc hành động |
| Workspace thư viện mini | Chính sách, bảng thiết kế, ảnh và yêu cầu nhiều vai | Quan sát Agent/Team trong sản phẩm; tách khỏi bộ đánh giá công khai |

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
| Team sản phẩm | 64.000 input; 10.000 output; 8 công cụ; 240 giây cho toàn lượt | Một yêu cầu gốc gồm ba nhiệm vụ độc lập |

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

Native hybrid trừ BM25 có chênh lệch Recall@5 -2,80 điểm phần trăm, khoảng tin cậy 95% [-7,29; +1,73]. Trên nhóm chỉ ảnh, mức tăng là khoảng 26,11 điểm phần trăm; trên nhóm chỉ văn bản lại giảm khoảng 66,67 điểm phần trăm. Tác động trái chiều cho thấy cần lựa chọn hoặc cân bằng phương thức theo mục tiêu, thay vì suy luận rằng nhiều kênh luôn tốt hơn. Phép loại bỏ thành phần không điều chỉnh lại trọng số sau khi xem kết quả.

### 6.3.1. Bảo toàn chi tiết sau truy hồi

Phép kiểm thành phần này giữ nguyên đầu vào đã truy hồi và cách chọn tối đa năm nguồn, chỉ thay cơ chế nén ngữ cảnh. Ba câu hỏi trên bộ học liệu thiết kế nội bộ yêu cầu đọc trạng thái giao diện, quyền theo vai trò và quan hệ ERD. Mười lăm chi tiết/điều kiện được xác định trước khi đo; cả 15 đều hiện diện trong đầu vào của hai cơ chế. Phép đo chạy bộ truy hồi và hàm nén thực, không gọi mô hình sinh.

Bảng 6.6. Chi tiết được giữ sau nén trên cùng đầu vào

| Nhóm nguồn | Chi tiết cần giữ | Nén câu văn | Bảo toàn cấu trúc |
|---|---|---|---|
| Ảnh giao diện | 6 | 3/6 | 6/6 |
| Ma trận quyền | 5 | 4/5 | 5/5 |
| Sơ đồ ERD | 4 | 4/4 | 4/4 |
| Tổng | 15 | 11/15 | 15/15 |

Tỷ lệ giữ chi tiết tăng từ 73,33% lên 100%, tương đương 26,67 điểm phần trăm trên bộ kiểm này. Những chi tiết được phục hồi gồm vai trò thao tác, trạng thái đang mượn, thời hạn và một dòng quyền bị từ chối. Tổng chiều dài ngữ cảnh tăng từ 4.180 lên 10.377 ký tự. Vì vậy, lợi ích đi kèm chi phí ngữ cảnh; số ký tự không được đồng nhất với token do nhà cung cấp tính phí.

Kết quả hỗ trợ cơ chế bảo toàn thông tin của D1 trên ba truy vấn phát triển, không thay Recall@5 của MultiModalQA, không đo câu trả lời cuối và không thiết lập ưu thế thống kê. Mười lăm kiểm tra nằm trong ba nguồn/câu hỏi có liên quan, không phải 15 mẫu độc lập. Cơ chế chọn kênh thích ứng vẫn cần được đo trên tập khóa mới trước khi nhận là cải thiện truy hồi tổng thể.

## 6.4. Năm phương pháp đối sánh và hai biến thể sản phẩm

Bảng 6.7. Cấu hình trả lời và sự khác biệt phương pháp

| Mã | Cơ chế thực hiện | Phạm vi |
|---|---|---|
| B0 | Một lần trả lời không nguồn | Mốc chat không retrieval và không pixel |
| M02 | RAG: truy hồi một lần, cung cấp top-5 rồi sinh [1] | Bản điều chỉnh dùng model cloud chung; không checkpoint RAG gốc |
| M03 | ReAct-style: quyết định, đọc văn bản, quan sát, trả lời [6] | Tối đa ba quyết định và một câu trả lời; chỉ đọc nguồn đã cấp |
| M04 | MM-ReAct-style với công cụ xem ảnh thật [13] | Model vision thay các dịch vụ chuyên biệt của bài gốc |
| M05 | Magentic-One-style: sổ nhiệm vụ, chuyên gia riêng, tổng hợp [14] | Tối đa hai nhiệm vụ, một phản hồi bổ sung; thực thi tuần tự dưới ngân sách chung |
| P0 | quy trình bằng chứng của sản phẩm, không Critic | Biến thể loại bỏ kiểm chứng |
| P1 | Cùng quy trình, có Critic và cổng citation | Kiểm chứng và điều chỉnh có giới hạn |

SAKT [12] là phương pháp thứ năm trong danh mục nghiên cứu nhưng được đối sánh ở bài toán người học, không đặt vào bảng QA. M03-M05 là các bản điều chỉnh chỉ đọc: không cấp web, terminal hoặc nguồn ngoài năm tài nguyên đã khóa. Chúng giúp khảo sát cơ chế điều phối trong điều kiện kiểm soát, không phải tái lập toàn bộ môi trường hoặc framework của bài gốc.

P0/P1 sử dụng mã lập kế hoạch, tạo đáp án, Critic và cổng citation của sản phẩm được cố định cho phép đo. Repository trong bộ nhớ và nguồn truy hồi cố định được dùng để kiểm soát đầu vào. Phép đo này khác với kiểm thử đầu-cuối của API, cơ sở dữ liệu, stream và giao diện. M05 có ngữ cảnh chuyên gia riêng nhưng không đồng nhất với Agent Team sản phẩm, vốn có trạng thái nhiệm vụ bền vững và worker đồng thời.

## 6.5. Kết quả hỏi đáp có kiểm soát

Bảng 6.8. QA lượt đo chính trên cùng 140 câu

| Cấu hình | EM (%) | F1 (%) | Có đáp án / 140 |
|---|---|---|---|
| B0 | 18,57 | 24,87 | 69/140 |
| M02 | 35,00 | 42,23 | 83/140 |
| M03 | 20,71 | 21,40 | 38/140 |
| M04 | 32,86 | 38,89 | 73/140 |
| M05 | 27,14 | 33,49 | 66/140 |
| P0 | 22,86 | 27,82 | 54/140 |
| P1 | 27,14 | 31,64 | 64/140 |

Bảng 6.8 là kết quả vận hành trên toàn bộ 140 câu của mỗi cấu hình, không phải độ đúng có điều kiện trên riêng các câu đã cung cấp được đáp án. Độ phủ đầu ra khác nhau giữa các cấu hình; do đó các điểm phản ánh đồng thời khả năng tạo đáp án và mức khớp với tham chiếu. Không coi một đầu ra có cấu trúc hoặc có citation là mặc nhiên đúng nội dung.

![Hình 6.2. EM và F1 vận hành của bảy cấu hình QA](assets/measurements/qa_current.png)

Hình 6.2. EM và F1 vận hành của bảy cấu hình QA

M02 đạt EM 35,00% và F1 42,23%, cao hơn B0 là 18,57% và 24,87%. M04 đạt F1 38,89%, cao hơn M03 là 21,40% trong phép đo có nhu cầu ảnh. M05 đạt F1 33,49%; kết quả này không chứng minh điều phối nhiều chuyên gia luôn tốt hơn quy trình RAG một lần. Độ phức tạp bổ sung chỉ có ý nghĩa khi đem lại giá trị nhiệm vụ tương xứng.

Bảng 6.9. Chênh lệch F1 ghép cặp theo cụm nguồn

| So sánh | Chênh lệch (điểm %) | khoảng tin cậy 95% (điểm %) |
|---|---|---|
| RAG so với chat không nguồn | 17,36 | [8,98; 25,90] |
| Có công cụ ảnh so với chỉ văn bản | 17,49 | [11,88; 23,44] |
| Có Critic so với bỏ Critic | 3,81 | [-2,49; 10,11] |
| Nhóm chuyên gia so với RAG | -8,74 | [-15,64; -1,64] |

P1 cao hơn P0 khoảng 3,81 điểm F1 nhưng khoảng tin cậy 95% [-2,49; +10,11] chứa 0, nên chưa kết luận khác biệt bền vững trên các nguồn mới. So sánh M04-M03 cho thấy lợi ích của khả năng đọc ảnh trong thiết kế này; kết luận không được mở rộng thành mức cải thiện của mọi mô hình vision hoặc mọi bộ dữ liệu.

### 6.5.1. Độ nhạy của kết quả vận hành

Phân tích độ nhạy giữ nguyên model, nguồn, giới hạn tài nguyên và tập 140 câu hỏi. Quan sát bổ sung chỉ áp dụng cho các cặp câu hỏi và cấu hình có lỗi thực thi hoặc sai cấu trúc đầu ra; không lựa chọn theo điểm đáp án tham chiếu. Bảng 6.10 được báo cáo riêng, không thay kết quả chính ở Bảng 6.8 và không phải tập kiểm độc lập hoặc phép lặp đầy đủ cho mọi câu hỏi.

Bảng 6.10. Phân tích độ nhạy trên cùng 140 câu hỏi

| Cấu hình | EM (%) | F1 (%) | Diễn giải |
|---|---|---|---|
| B0 | 20,71 | 27,06 | Phân tích độ nhạy |
| M02 | 35,71 | 42,94 | Phân tích độ nhạy |
| M03 | 21,43 | 22,47 | Phân tích độ nhạy |
| M04 | 33,57 | 39,61 | Phân tích độ nhạy |
| M05 | 27,86 | 34,20 | Phân tích độ nhạy |
| P0 | 22,86 | 27,82 | Phân tích độ nhạy |
| P1 | 29,29 | 34,01 | Phân tích độ nhạy |

### 6.5.2. Phân rã kết cục và nguyên nhân điểm vận hành

Để phân biệt chất lượng trả lời với khả năng hoàn tất, Bảng 6.11 phân rã 140 ca của mỗi cấu hình theo bản ghi gốc và điểm EM chính thức. Các cột là kết cục loại trừ nhau, không loại ca lỗi khỏi mẫu số. “Chưa khớp hoàn toàn” có thể vẫn nhận F1 từng phần; không tự động được gán là bịa đặt. “Từ chối” là trạng thái abstained trong bản ghi, chưa có nhãn độc lập để xác định từ chối đúng hay sai.

Bảng 6.11. Phân rã đủ 140 ca theo cấu hình

| Cấu hình | Khớp EM | Đáp án chưa khớp hoàn toàn | Từ chối | Dịch vụ | Giao thức |
|---|---|---|---|---|---|
| B0 | 26 | 43 | 48 | 23 | 0 |
| M02 | 49 | 34 | 38 | 19 | 0 |
| M03 | 29 | 9 | 77 | 24 | 1 |
| M04 | 46 | 27 | 40 | 22 | 5 |
| M05 | 38 | 28 | 28 | 27 | 19 |
| P0 | 32 | 22 | 68 | 18 | 0 |
| P1 | 38 | 26 | 48 | 28 | 0 |

P1 có 48 ca từ chối so với 68 của P0, đồng thời tăng số đáp án từ 54 lên 64 và số khớp hoàn toàn từ 32 lên 38. Tuy nhiên, P1 còn 28 lỗi dịch vụ so với 18 của P0. Đối với M02, 49 ca khớp hoàn toàn trong khi 34 ca có đáp án chưa khớp hoàn toàn, 38 ca từ chối và 19 ca lỗi dịch vụ. Do đó, khoảng cách EM/F1 không chỉ phản ánh chất lượng suy luận thuần túy. Bảng trạng thái không đủ để chứng minh Critic là nguyên nhân trực tiếp của mọi lần từ chối.

Trên các đáp án đã phát hành của M02, sáu ca không có nguồn chuẩn nào trong top-5; ở P0 và P1 lần lượt là ba và bốn ca. Đây là tín hiệu về hạn chế tập bằng chứng, không phải nhãn rằng mọi đáp án còn lại đã được nguồn hỗ trợ. Việc có ít nhất một nguồn chuẩn chưa bảo đảm có đủ tất cả nguồn cho câu hỏi nhiều bước. B0 không được cấp nguồn nên không phân tích độ đủ bằng chứng của B0 từ danh sách truy hồi dùng chung.

Không có ca budget_error trong lượt QA chính theo bộ thu kết quả. Điều này không chứng minh Agent Team không bao giờ hết ngân sách, vì hai môi trường thực thi khác nhau. Các nguyên nhân ngữ nghĩa như đọc nhầm ô, từ chối không phù hợp, thiếu một phần đáp án hoặc trả lời sai dù nguồn đúng cần được thẩm định từ câu hỏi, đáp án và vị trí bằng chứng. Chưa có bộ nhãn độc lập đầy đủ để báo tỷ lệ từng nguyên nhân này; không suy số lượng từ một vài ví dụ.

### 6.5.3. Chi phí quan sát và giới hạn so sánh

Bảng 6.12. Tổng usage quan sát và số lần gọi chưa có usage

| Cấu hình | Input đã báo | Output đã báo | Gọi chưa có usage |
|---|---|---|---|
| B0 | 45.974 | 7.821 | 23 |
| M02 | 821.234 | 7.270 | 19 |
| M03 | 597.568 | 8.389 | 108 |
| M04 | 968.431 | 9.233 | 102 |
| M05 | 1.223.721 | 34.732 | 27 |
| P0 | 819.594 | 14.200 | 18 |
| P1 | 2.463.176 | 112.133 | 28 |

Các tổng token trên là phần usage được nhà cung cấp báo, không phải tổng chi phí hoàn chỉnh. Một số lời gọi không có usage nên không gán bằng 0 hoặc suy tiền từ bảng này. P1 có nhiều token quan sát hơn P0 do thêm kiểm chứng/sửa, nhưng chưa có bằng chứng rằng chi phí thêm luôn đổi được chất lượng tốt hơn RAG. Phép đối sánh giữ cùng trần tài nguyên, không ép các cấu hình tiêu đúng cùng số token. Đánh giá chi phí đầy đủ cần usage từng lần gọi và giá model tại thời điểm chạy.

Từ các kết quả trên, điểm cần cải thiện là lựa chọn đúng bằng chứng và giữ cấu trúc trước khi sinh, giảm lỗi giao thức, kiểm soát số lần gọi và hiệu chuẩn mức thận trọng của kiểm chứng. Đây là giả thuyết cải tiến có cơ sở quan sát, không phải kết quả đã tăng điểm trên một tập kiểm mới. Việc bổ sung đánh giá citation precision và từ chối phù hợp cần nhãn ở mức claim và câu hỏi; Bảng 6.17 chỉ đo phản hồi RAGTruth nên không được dùng thay các chỉ số đó.

## 6.6. Tác tử riêng và sử dụng công cụ

Tác tử riêng được đánh giá ở hai cấp. M03 đo cơ chế chọn hành động trên bộ QA có kiểm soát; tình huống thư viện mini quan sát việc Agent sản phẩm tự đọc nguồn được cấp, sử dụng công cụ và lưu câu trả lời có trích dẫn. Hai cấp này có mục tiêu khác nhau và không cộng thành một tỷ lệ chính xác chung.

Bảng 6.13. Quan sát tác tử riêng trong sản phẩm

| Yêu cầu | Hành vi được quan sát | Kết quả được lưu |
|---|---|---|
| Xác minh giới hạn và thời hạn mượn | Agent đọc chính sách trong workspace bằng công cụ được cấp | Tối đa ba phiếu đang mở; thời hạn 14 ngày; có citation |
| Phân biệt nguồn của phát biểu | Câu trả lời gắn nguồn thay vì chỉ nêu kết luận | Có bản ghi câu trả lời và nguồn tham chiếu |
| Giới hạn tài nguyên | Ngân sách tích lũy theo lượt, không reset qua mỗi bước | Một lượt đã ghi 6.142 token vào, 306 token ra, một công cụ, ba bước |

Kết quả trên xác nhận khả năng vận hành vòng lặp có công cụ ở tình huống đã quan sát. Đánh giá này chưa là một nghiên cứu lớn về độ chính xác của Agent riêng; kiểm tra nội dung và mức hỗ trợ của từng phát biểu vẫn là tiêu chí riêng, không được suy ra từ trạng thái kết thúc của vòng lặp.

## 6.7. Phối hợp Agent Team trong sản phẩm

Yêu cầu tích hợp gồm ba công việc độc lập: kiểm tra chính sách mượn, xác minh khóa ngoại trong bảng thiết kế và kiểm tra tình trạng quyết định mức phạt. Trưởng nhóm phân công theo vai trò; thành viên có phiên thực thi và vòng công cụ riêng. Kết quả nhiệm vụ được lưu trước khi công bố, sau đó trưởng nhóm tổng hợp các kết quả công khai. Worker không được cấp lại toàn bộ ngân sách root.

Bảng 6.14. Phân công và kết quả tình huống nhóm

| Vai trò | Công việc | Kết quả nội dung chính |
|---|---|---|
| Phân tích yêu cầu | Đọc chính sách mượn | Ba phiếu đang mở; thời hạn 14 ngày |
| Thiết kế dữ liệu | Đọc bảng khóa ngoại | Loan tham chiếu Copy/Reader; Reservation tham chiếu Book/Reader |
| Kiểm tra chất lượng | Xác minh thông số chính sách | Mức phạt mỗi ngày chưa được quyết định; không tự gán số mặc định |
| Trưởng nhóm | Tổng hợp sau khi nhận kết quả | Bản trả lời chung giữ riêng quy tắc đã biết và thông số chưa xác định |

Bảng 6.15. Tài nguyên và mức hoàn tất của tình huống nhóm

| Chỉ tiêu | Quan sát |
|---|---|
| nhiệm vụ có kết quả hoàn tất | 3/3 |
| Worker chồng thời gian thực thi | Ba worker |
| Token đầu vào / giới hạn | 46.419 / 64.000 |
| Token đầu ra / giới hạn | 3.766 / 10.000 |
| Công cụ / giới hạn | 6 / 8 |
| Bước thực thi | 14 |
| Lập lại kế hoạch | 0 |

Trong tình huống tích hợp, cả ba nhiệm vụ đều hoàn tất; ba thành viên có thời gian xử lý chồng lấp và gửi kết quả riêng trước khi trưởng nhóm tổng hợp. Thời gian của lượt chạy là khoảng 156 giây. Báo cáo token gồm số liệu từ nhà cung cấp ở 13 lần gọi và một lần ước lượng. Kết quả xác nhận nhóm có thể phối hợp đồng thời trong tình huống này; chưa có phép đo đối chứng với cách chạy tuần tự hoặc chỉ dùng trưởng nhóm. Đây là một ca phát triển, chưa đủ để đánh giá độ ổn định hay chất lượng nội dung bởi người chấm độc lập.

### 6.7.1. Đối sánh thăm dò trên cùng phiên bản sản phẩm

Hai yêu cầu thiết kế mới được định trước: đối chiếu chính sách, hàng đợi và điều kiện biên; đối chiếu giao diện, quyền và quan hệ dữ liệu. Mỗi yêu cầu được chạy bằng RAG, Agent độc lập, Team và Team bỏ ngữ cảnh đồng đội. Bốn cấu hình dùng đúng gemini-3.5-flash-lite, cùng tám học liệu và cùng hash mã sản phẩm; trần tổng 64.000 input, 10.000 output, tám tool và 240 giây, pilot cho phép tối đa 20 bước. Mỗi cặp chỉ được thử một lần, không gửi lại ca lỗi.

Ở cấu hình loại bỏ thành phần, hệ thống không chuyển phản hồi của thành viên khác cho tác tử đang xử lý và không dùng kênh trao đổi giữa các thành viên. Việc giao nhiệm vụ, công cụ, nguồn, trạng thái và kết quả vẫn được giữ để trưởng nhóm tổng hợp. Phép đo này kiểm tra riêng ảnh hưởng của thông tin đồng đội; bộ lập lịch và cơ chế thực thi nhóm vẫn hoạt động.

Bảng 6.16. Kết cục của tám cặp yêu cầu–cấu hình

| Cấu hình | Đã thử | Có phản hồi công bố | Gọi vật lý | HTTP 503 |
|---|---|---|---|---|
| RAG | 2 | 2 | 9 | 1 |
| Agent | 2 | 0 | 2 | 2 |
| Team | 2 | 0 | 10 | 2 |
| Team bỏ ngữ cảnh đồng đội | 2 | 0 | 11 | 4 |

Tổng cộng có 32 lần gửi vật lý, 23 HTTP 200 và chín HTTP 503. Mã lỗi dịch vụ ghi nhận thiếu năng lực phục vụ model; không đồng nhất với hết quota tài khoản. Sau lỗi 503, ca đó được giữ nguyên; đợt tiếp tục chỉ chuyển sang cặp chưa thử. Kết cục được báo theo điều kiện khả dụng này, không xem 8/8 cặp đã thử là 8/8 ca thành công.

Trong đợt này, RAG có hai câu trả lời được công bố; Agent và hai cấu hình nhóm chưa tạo được câu trả lời cuối để chấm. Hai câu trả lời đó cũng chưa được người chấm độc lập đánh giá theo thang 100 điểm đã định trước. Vì vậy, kết quả chưa cho phép so sánh chất lượng khi dịch vụ hoạt động bình thường hoặc kết luận về ảnh hưởng của việc bỏ thông tin đồng đội. Các lần gửi lỗi vẫn được giữ trong tổng số lượt đã thử; ca 3/3 nhiệm vụ ở Bảng 6.15 là một tình huống khác và không được dùng để thay thế.

Hai yêu cầu thuộc các tình huống thiết kế nội bộ, không đại diện cho 24 nhiệm vụ mới hoặc nhiều lĩnh vực học liệu. Kết quả vận hành này được báo riêng, không gộp vào F1 của 140 câu MultiModalQA và không chứng minh nhóm Agent vượt RAG. Muốn so sánh chất lượng cần có đủ đầu ra trong cùng điều kiện và được chấm theo cấu hình ẩn danh.

## 6.8. Kiểm chứng nội dung trên RAGTruth

Thành phần Critic được đánh giá trên 150 nguồn QA khác nhau thuộc official test của RAGTruth [8], mỗi nguồn một phản hồi. Việc chọn mẫu không dùng nhãn. Critic nhận nguồn và phản hồi nhưng không thấy nhãn tham chiếu; nguồn được giữ đầy đủ trong miền độ dài đã định. Phép đo thực hiện ở mức phản hồi, không thay cho đánh giá vị trí từng span.

Bảng 6.17. Chất lượng phát hiện phản hồi không được nguồn hỗ trợ

| Phương pháp | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Critic hiện tại | 74,00 | 37,70 | 95,83 | 54,12 |
| Luôn chấp nhận | 84,00 | 0,00 | 0,00 | 0,00 |
| Luôn từ chối | 16,00 | 16,00 | 100,00 | 27,59 |

![Hình 6.3. Ma trận đánh giá Critic trên 150 phản hồi RAGTruth](assets/measurements/critic_current.png)

Hình 6.3. Ma trận đánh giá Critic trên 150 phản hồi RAGTruth

Trong 150 phản hồi, 24 trường hợp thuộc nhóm có lỗi và 126 trường hợp thuộc nhóm không lỗi. Critic phát hiện đúng 23 trường hợp có lỗi, cảnh báo nhầm 38 trường hợp không lỗi, bỏ sót một trường hợp lỗi và nhận diện đúng 88 trường hợp không lỗi. Tương ứng, precision là 37,70%, recall 95,83% và F1 54,12%. Recall cao cho thấy Critic phát hiện được phần lớn phản hồi có lỗi, nhưng số cảnh báo nhầm còn lớn. Accuracy đạt 74,00%, thấp hơn mốc 84,00% của cách luôn chấp nhận; do đó chỉ số accuracy riêng lẻ không cho thấy Critic tốt hơn.

Khoảng tin cậy 95% của recall là [79,76%; 99,26%], còn tỷ lệ cảnh báo nhầm 38/126 khoảng 30,16%, khoảng tin cậy 95% [22,83%; 38,66%]. Các số đo phản ánh một model và tập con công khai đã tiếp xúc trong phát triển, chưa đủ để kết luận về mọi lĩnh vực học liệu.

## 6.9. Dự đoán trạng thái người học

Dữ liệu Cognitive Tutor example được chia theo người học với seed 20261127: train 352 người và 10.074 tương tác; dev 117 người và 3.449 tương tác; test 118 người và 3.334 tương tác. Mỗi dự đoán chỉ dùng lịch sử trước tương tác đang xét. Sau khi dự đoán mới cập nhật quan sát, tránh đưa đáp án hiện tại hoặc tương lai vào đặc trưng.

SAKT được tái triển khai bằng PyTorch [12], dùng một khối attention, embedding 50 chiều, năm attention head, dropout 0,2 và Adam với learning rate 0,001. Chọn checkpoint bằng dev log loss; quá trình dừng sau 40 epoch và chọn epoch 32. Checkpoint được khóa trước khi suy luận test. Phương pháp dùng skill ID, BOS và right padding; không nhận là trọng số hoặc toolkit nguyên bản của tác giả.

Bảng 6.18. Dự đoán trên 3.334 tương tác test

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

Bảng 6.19. Chênh lệch Brier của SAKT theo bootstrap người học

| Đối chứng | SAKT trừ đối chứng | khoảng tin cậy 95% |
|---|---|---|
| Beta sản phẩm | -0,032138 | [-0,043070477; -0,018918996] |
| Logistic lịch sử | -0,012797 | [-0,022600679; -0,000000096] |

Mỗi người học có trọng số bằng nhau trong bootstrap. Cận trên của chênh lệch SAKT-logistic rất gần 0, vì vậy cần tránh phóng đại mức chắc chắn. Bộ dữ liệu là example subset đã được dùng trong phát triển; một seed và một cấu hình chưa đại diện cho đánh giá nhiều tập kiểm độc lập. Dự đoán tương tác kế tiếp không chứng minh hành động học được đề xuất làm tăng kết quả học tập.

### 6.9.1. Ý nghĩa và giới hạn của Beta trong quá trình vận hành

So với tiên nghiệm kỹ năng, Beta chỉ tăng AUC từ 0,655884 lên 0,661616 nhưng Brier tăng từ 0,220785 lên 0,227621 và log loss tăng từ 0,632165 lên 0,646094. Chênh lệch Brier là +0,006836, tức bất lợi cho Beta trên tập này. Kết quả không đủ để khẳng định Beta có xác suất được hiệu chuẩn tốt hơn chỉ vì có làm trơn tiên nghiệm. AUC đo thứ hạng, còn Brier/log loss đánh giá sai lệch dự đoán theo tiêu chuẩn khác nhau; không dùng AUC để che khuất mức suy giảm còn lại.

Có ba giả thuyết cần kiểm trước khi thay mô hình: số quan sát mỗi kỹ năng còn ít; trọng số của nguồn quan sát chưa phản ánh độ tin cậy; và cách tổng hợp không mô hình hóa thay đổi kiến thức theo thời gian. Đây là giả thuyết chẩn đoán, chưa phải phân rã nguyên nhân đã đo. Phép kiểm tiếp theo cần khóa trước các nhóm 0–1, 2–4 và từ 5 quan sát, đo Brier/log loss và đường hiệu chuẩn theo nhóm; chỉ học bộ hiệu chuẩn trên train/dev rồi khóa trước test. Không tối ưu trên chính test đã báo.

Trong sản phẩm, ước lượng Beta cung cấp trạng thái tổng hợp để chính sách chọn hành động học. Mức tin cậy và số quan sát giới hạn khả năng cá nhân hóa; khi dữ liệu chưa đạt điều kiện, hệ thống chuyển sang bài chẩn đoán. Cách làm này giảm ảnh hưởng của số quan sát quá ít nhưng vẫn có sai số ước lượng. Logistic và SAKT chỉ được dùng làm đối chứng trên dữ liệu lịch sử; chúng chưa được tích hợp vào sản phẩm.

## 6.10. Quyết định học tập và tuân thủ ràng buộc

Đánh giá hành động dùng 32 tình huống thuộc tám họ đặc tả, kiểm chủ đề, thời lượng, độ tin cậy, căn cứ và điều kiện phê duyệt. Weakest-only chọn kỹ năng yếu nhất, due-first ưu tiên đến hạn, LLM-only sinh hành động từ cùng hồ sơ/mục tiêu, còn chính sách sản phẩm dùng quy tắc và trạng thái người học. Nhãn chuẩn của phép đo là đặc tả ràng buộc, không phải nhãn tối ưu sư phạm do chuyên gia cung cấp.

Bảng 6.20. Tuân thủ đồng thời các ràng buộc hành động

| Phương pháp | Đạt / số tình huống | Tỷ lệ (%) |
|---|---|---|
| Weakest-only | 4/32 | 12,50 |
| Due-first | 4/32 | 12,50 |
| LLM-only Sonnet | 25/32 | 78,13 |
| chính sách sản phẩm | 32/32 | 100,00 |

chính sách đáp ứng toàn bộ các ràng buộc đã định trong bộ phát triển, trong khi LLM-only đạt 25/32. Kết quả hỗ trợ vai trò của lớp kiểm tra điều kiện trong việc tạo hành động hợp lệ. Nó chưa chứng minh tính hữu ích sư phạm, thời điểm học tối ưu hoặc mức tiến bộ của người dùng; các mục tiêu đó cần đánh giá với chuyên gia và người học thực.

### 6.10.1. Kiểm tra luồng quan sát và quyết định

Một phép kiểm kỹ thuật khác chạy qua API và cơ sở dữ liệu bằng tám bộ bài làm kiểm thử cùng chín trạng thái quyết định được định trước. Cả 142 điều kiện kiểm tra về chấm điểm, lưu quan sát, chủ sở hữu dữ liệu và quyết định đều đạt. Đây là dữ liệu kiểm thử đã được hoàn tác, không phải kết quả của 142 người học hay 142 quyết định do chuyên gia đánh giá.

Phép kiểm này bổ sung bằng chứng tích hợp cho D3: bài làm đi qua chấm tại máy chủ, tạo quan sát có nguồn và ảnh hưởng tới nhánh quyết định. Nó không thay bộ 32 tình huống ràng buộc, không đo learning gain và không biến câu trả lời do trợ lý tạo thành bài làm độc lập của con người. Chưa có đánh giá khuyến nghị từ chuyên gia hoặc thử nghiệm đối chứng tác động của TheDocAI trên người học thật.

## 6.11. Tổng hợp và phạm vi kết luận

Bảng 6.21. Tổng hợp theo ba trọng tâm đề tài

| Trọng tâm | Kết quả được ghi nhận | Phạm vi kết luận |
|---|---|---|
| Học liệu đa phương thức | 420 câu truy hồi; 140 câu QA x7 cấu hình; ảnh và bảng gốc | Tác động phụ thuộc dạng câu hỏi và cấu hình hợp nhất |
| AI đa tác tử tự chủ | Một tình huống tích hợp hoàn thành 3/3 nhiệm vụ. Đợt đối sánh có 32 lần gửi; 23 phản hồi HTTP 200, chín lỗi HTTP 503; chỉ hai câu trả lời RAG được công bố, chưa có đầu ra cuối của Agent hoặc nhóm Agent để chấm | Đã xác nhận nhóm hoàn thành đủ nhiệm vụ trong một tình huống. Chưa có câu trả lời cuối của Agent hoặc nhóm Agent để chấm độc lập, nên chưa thể so sánh chất lượng hoặc độ ổn định |
| Thử nghiệm với người học | Dự đoán trên dữ liệu lịch sử; chính sách đáp ứng 32/32 tình huống; kiểm tra luồng kỹ thuật đạt 142/142 điều kiện | Chưa có thử nghiệm can thiệp với người dùng TheDocAI, chưa đo điểm trước–sau hoặc tiến bộ học tập |

Đánh giá tách ba phần: chất lượng từng thành phần, đối sánh hỏi đáp có kiểm soát và các tình huống tích hợp trong sản phẩm. Bảng hỏi đáp dùng một mô hình cố định; chế độ tự chọn mô hình của sản phẩm được đánh giá riêng vì có thể chọn mô hình khác. Do đó, số liệu từ hai cách chạy không được gộp vào cùng một phép so sánh.

Phạm vi nghiên cứu gồm các tập con dữ liệu công khai và một số tình huống phát triển. Các biến thể đối sánh có điều chỉnh về môi trường, công cụ hoặc cách triển khai; P0 và P1 chỉ là hai cấu hình hỏi đáp, không đại diện cho toàn bộ quy trình của nhóm Agent. Tỷ lệ câu có đáp án khác nhau giữa các cấu hình, vì vậy EM/F1 được báo trên toàn bộ mẫu và không được hiểu là độ đúng trên một tập đáp án đầy đủ. Kết quả thăm dò và một tình huống tích hợp chưa đủ để xác lập quan hệ nhân quả hay khả năng vận hành ở quy mô lớn.

### 6.11.1. Trả lời trực tiếp các câu hỏi nghiên cứu

Bảng 6.22. Liên kết câu hỏi, đóng góp và bằng chứng

| Câu hỏi nghiên cứu / đóng góp | Kết quả quan sát | Kết luận được hỗ trợ |
|---|---|---|
| Truy hồi và giữ bằng chứng (câu hỏi 1, đóng góp 1) | Truy hồi đa phương thức đạt Recall@5 65,82%, truy hồi văn bản 71,13%; kênh ảnh có lợi ích ở nhóm câu hỏi phù hợp. Phép thử giữ chi tiết tăng từ 11/15 lên 15/15 trên ba truy vấn | Kênh ảnh có ích theo một số dạng câu hỏi nhưng chưa cải thiện truy hồi tổng thể. Phép thử giữ chi tiết có quy mô nhỏ và chưa đo chất lượng hỏi đáp |
| Kiểm chứng câu trả lời (câu hỏi 2, đóng góp 1) | Quy trình có Critic cao hơn cấu hình không Critic 3,81 điểm F1; khoảng tin cậy 95% bao gồm 0. Trên RAGTruth, Critic ghi nhận TP=23, FP=38, FN=1, TN=88 | Critic phát hiện phần lớn phản hồi có lỗi nhưng còn nhiều cảnh báo nhầm. Chưa có bằng chứng cải thiện hỏi đáp ổn định so với RAG |
| Điều phối nhiều bước (câu hỏi 3, đóng góp 2) | Một tình huống tích hợp hoàn tất 3/3 nhiệm vụ và có phản hồi riêng từ thành viên. Đợt đối sánh chưa có câu trả lời cuối của Agent hoặc nhóm Agent để chấm độc lập | Cơ chế điều phối đã hoạt động trong tình huống được ghi nhận; chưa đủ số liệu để kết luận nhóm Agent tốt hơn về chất lượng, tốc độ hoặc độ ổn định |
| Quyết định học tập (câu hỏi 4, đóng góp 3) | Mô hình được đánh giá trên dữ liệu lịch sử; chính sách đáp ứng 32/32 tình huống; kiểm tra kỹ thuật đạt 142/142 điều kiện | Kết quả cho thấy mức dự đoán và tuân thủ trong các phép đo đã thực hiện. Chưa có thử nghiệm với người dùng TheDocAI để đánh giá khuyến nghị hoặc mức tiến bộ học tập |

### 6.11.2. Nguy cơ đối với tính hợp lệ

Về tính hợp lệ nội tại, các cấu hình được dùng cùng câu hỏi và trần tài nguyên nhưng số lần gọi khác nhau, nên xác suất gặp lỗi dịch vụ không nhất thiết bằng nhau. Kết quả vận hành giữ mọi ca trong mẫu số; so sánh có điều kiện chỉ trên các đáp án thành công sẽ tạo thiên lệch chọn mẫu. Phân tích độ nhạy không phải lượt lặp đầy đủ và không thay thế bảng chính.

Về tính hợp lệ đo lường, EM/F1 của đáp án ngắn khác đúng/đủ một yêu cầu thiết kế nhiều phần. Trích dẫn mở được nguồn khác phát biểu được nguồn hỗ trợ; nhiệm vụ completed khác đáp án đúng. Accuracy trên RAGTruth lệch nhãn phải được đọc cùng precision, recall và số TP/FP. Brier của dự đoán tương tác không phải hiệu quả sư phạm của một hành động.

Về khả năng khái quát, MultiModalQA dùng candidate pool theo câu, không phải truy hồi toàn kho; các tập con đã tiếp xúc trong phát triển và chỉ dùng một số model/seed. Mẫu Team theo tình huống phát triển không đại diện cho mọi yêu cầu nhiều tác tử. Cognitive Tutor example là tập lịch sử có kỹ năng xác định, khác dữ liệu hỗ trợ học đa lĩnh vực trong sản phẩm. Các kết luận vì vậy gắn với điều kiện phép đo đã mô tả.

Về độ tin cậy thống kê, các câu chung nguồn và tương tác chung người học có phụ thuộc; bootstrap theo cụm không biến chúng thành mẫu độc lập. Các so sánh là khám phá và chưa điều chỉnh nhiều kiểm định. Chưa có nhãn chuyên gia độc lập cho toàn bộ claim/khuyến nghị và chưa có nghiên cứu can thiệp người học, nên không suy được kết luận nhân quả về learning gain.

### 6.11.3. Khả năng tái lập và truy vết kết quả

Mỗi phép đo gắn với danh sách mẫu, cấu hình model, ngân sách, mã kiểm tra toàn vẹn và kết quả mức ca. Đối sánh trước/sau thay đổi mã hoặc khác model được lưu thành các nhóm riêng, không chọn điểm tốt nhất để thay bảng chính. Hồ sơ kiểm lại gồm protocol, dự đoán, scorer và summary, được nhận diện theo mã phép đo và SHA-256. Thông tin xác thực, token truy cập và nội dung suy nghĩ nội bộ không thuộc gói tái lập.

Việc chấm lại EM/F1 từ dự đoán, thống kê trạng thái và kiểm hash không cần gọi AI. Tái chạy suy luận cần đúng nguồn, model và ngân sách; khả năng phục vụ của model cloud có thể thay đổi. Phiên bản source và cấu hình được nhận diện bằng hash thay vì coi tên model hoặc ngày xuất báo cáo là bảo đảm môi trường tương đương.

# CHƯƠNG 7. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1. Kết quả đạt được

Đề tài xây dựng TheDocAI như một hệ thống web tích hợp quản lý học liệu, hỏi đáp có bằng chứng, tác tử độc lập, nhóm tác tử và hỗ trợ quyết định học tập cá nhân. Học liệu văn bản, bảng và ảnh được gắn nguồn và định vị; quyền, lịch sử và bộ nhớ được phân tách theo người dùng, workspace và tác tử. Các bề mặt tương tác dùng chung dịch vụ nền nhưng giữ mục tiêu và phạm vi riêng.

Các phép đo gồm 420 câu truy hồi, 140 câu hỏi cho bảy cấu hình, 150 phản hồi kiểm chứng, 3.334 tương tác kiểm tra của 118 người học trong dữ liệu lịch sử và 32 tình huống quyết định. Phép thử giữ chi tiết trên ba truy vấn tăng kết quả từ 11/15 lên 15/15, đồng thời cần ngữ cảnh dài hơn. Nhóm Agent hoàn thành 3/3 nhiệm vụ trong một tình huống tích hợp. Đợt đối sánh tám cặp RAG–Agent–Team ghi nhận 32 lần gửi, nhưng chỉ có hai phản hồi RAG được công bố; chưa có đầu ra cuối của Agent hoặc Team để chấm. Dữ liệu lịch sử và kiểm tra kỹ thuật không phải thử nghiệm đo tiến bộ của người dùng TheDocAI.

## 7.2. Đóng góp của đề tài

Đóng góp xuyên suốt của TheDocAI là chuỗi hỗ trợ học tập có căn cứ và trạng thái: học liệu được chuẩn hóa thành bằng chứng, tác tử thực hiện nhiệm vụ có kiểm soát, rồi trạng thái người học được dùng để lựa chọn bước học tiếp. Ba cơ chế dưới đây là phần hiện thực cụ thể của đóng góp này, không chỉ là việc bổ sung giao diện chat hoặc gọi một mô hình dưới nhiều vai.

Ở khâu tài liệu, hệ thống giữ tên nguồn, vị trí và phiên bản của đoạn trích, bảng hoặc ảnh được dùng để trả lời. Thông tin do tác tử khác gửi hoặc lấy từ lịch sử hội thoại không tự được xem là bằng chứng. Các phép đo trên 420 câu truy hồi, 140 câu hỏi đáp và 150 phản hồi kiểm chứng cho thấy khả năng tìm nguồn, trả lời và kiểm tra cần được đánh giá riêng; thêm nguồn không đồng nghĩa câu trả lời sẽ chính xác hơn.

Ở khâu phối hợp, máy chủ lưu người phụ trách, trạng thái và quan hệ phụ thuộc của từng nhiệm vụ. Mỗi thành viên xử lý trong phiên riêng; trưởng nhóm tổng hợp sau khi kết quả được lưu. Một ca tích hợp ghi nhận đủ ba nhiệm vụ hoàn tất và các thành viên gửi phản hồi trước phần tổng hợp. Ca này xác nhận luồng phối hợp đã chạy, nhưng chưa cho biết nhóm có tạo câu trả lời tốt hơn hay không.

Ở khâu hỗ trợ học tập, chính sách kiểm tra độ tin cậy, chủ đề, thời lượng và yêu cầu phê duyệt trước khi đưa ra hành động. Chính sách của sản phẩm đáp ứng 32/32 tình huống ràng buộc, so với 25/32 của mô hình ngôn ngữ chỉ sinh đề xuất. Phép đo SAKT và Beta ở mục 6.9 dự đoán kết quả làm bài trên dữ liệu lịch sử; chúng không đo tác động của việc dùng TheDocAI. Vì chưa có thử nghiệm với người học, báo cáo chưa kết luận hệ thống giúp cải thiện kết quả học tập.

### 7.2.1. Kết luận theo câu hỏi nghiên cứu

Câu hỏi nghiên cứu 1: kênh ảnh giúp truy hồi tốt hơn ở nhóm câu hỏi cần thông tin thị giác, nhưng truy hồi kết hợp ảnh và bảng chưa vượt cấu hình chỉ dùng văn bản về Recall@5 tổng thể. Phép thử nhỏ cho thấy giữ cấu trúc giúp hạn chế mất chi tiết; chưa có phép đo riêng xác nhận ảnh hưởng của việc này lên chất lượng câu trả lời và chi phí.

Câu hỏi nghiên cứu 2: Critic phát hiện 23 trong 24 phản hồi có lỗi, đồng thời cảnh báo nhầm 38 trong 126 phản hồi không lỗi. Chênh lệch F1 giữa hai cấu hình hỏi đáp có và không có Critic chưa có ý nghĩa thống kê trong khoảng tin cậy đã tính. Kết quả cho thấy Critic phát hiện được lỗi, nhưng chưa xác định được mức cân bằng phù hợp giữa phát hiện lỗi và từ chối câu trả lời.

Câu hỏi nghiên cứu 3: hệ thống đã điều phối và hoàn thành ba nhiệm vụ trong một tình huống tích hợp. Đợt đối sánh trên hai yêu cầu thiết kế chưa tạo đủ câu trả lời của Agent và nhóm Agent để chấm cùng tiêu chí. Vì vậy, kết quả hiện tại chưa cho phép kết luận nhóm Agent tốt hơn RAG hoặc Agent đơn về độ đúng, thời gian hay độ ổn định.

Câu hỏi nghiên cứu 4: mô hình trạng thái được đánh giá trên dữ liệu lịch sử, còn chính sách chọn hành động được kiểm tra theo các ràng buộc đã đặc tả. Phương pháp Beta của sản phẩm chưa đạt kết quả dự đoán cao nhất trong các đối chứng. Chưa có chuyên gia chấm độc lập các khuyến nghị và chưa có thử nghiệm với người học sử dụng TheDocAI; do đó, báo cáo chưa kết luận được mức phù hợp sư phạm hoặc mức tiến bộ học tập.

## 7.3. Hạn chế và phạm vi kết luận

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

[12] S. Pandey và G. Karypis, "A Self-Attentive model for Knowledge Tracing," Proceedings of the 12th International Conference on Educational Data Mining (EDM 2019), 2019. https://arxiv.org/abs/1907.06837

[13] Z. Yang và cộng sự, "MM-REACT: Prompting ChatGPT for Multimodal Reasoning and Action," arXiv preprint, 2023. https://arxiv.org/abs/2303.11381

[14] A. Fourney và cộng sự, "Magentic-One: A Generalist Multi-Agent System for Solving Complex Tasks," arXiv preprint, 2024. https://arxiv.org/abs/2411.04468

[15] G. V. Cormack, C. L. A. Clarke và S. Büttcher, “Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods,” trong Proceedings of the 32nd International ACM SIGIR Conference, ACM, 2009, tr. 758–759. DOI: 10.1145/1571941.1572114. https://doi.org/10.1145/1571941.1572114.

[16] S. Robertson và H. Zaragoza, “The Probabilistic Relevance Framework: BM25 and Beyond,” Foundations and Trends in Information Retrieval, tập 3, số 4, Now Publishers, 2009, tr. 333–389. DOI: 10.1561/1500000019. https://doi.org/10.1561/1500000019.

[17] A. T. Corbett và J. R. Anderson, “Knowledge tracing: Modeling the acquisition of procedural knowledge,” User Modeling and User-Adapted Interaction, tập 4, Kluwer Academic Publishers, 1995, tr. 253–278. DOI: 10.1007/BF01099821. https://doi.org/10.1007/BF01099821.

[18] P. Brusilovsky, “Adaptive Hypermedia,” User Modeling and User-Adapted Interaction, tập 11, Kluwer Academic Publishers, 2001, tr. 87–110. DOI: 10.1023/A:1011143116306. https://doi.org/10.1023/A:1011143116306.

[19] M. Cemri và cộng sự, “Why Do Multi-Agent LLM Systems Fail?,” arXiv:2503.13657v3, 2025. DOI: 10.48550/arXiv.2503.13657. https://arxiv.org/abs/2503.13657v3.

[20] Institute of Education Sciences, What Works Clearinghouse Procedures and Standards Handbook, Version 5.0, U.S. Department of Education, 2022, sửa đổi tháng 12/2022. https://ies.ed.gov/ncee/wwc/handbooks/. Truy cập 01/12/2026.

[21] C. Guo, G. Pleiss, Y. Sun và K. Q. Weinberger, “On Calibration of Modern Neural Networks,” trong Proceedings of the 34th International Conference on Machine Learning, PMLR, tập 70, 2017, tr. 1321–1330. https://proceedings.mlr.press/v70/guo17a.html.
