# Mô Tả Chi Tiết Đề Tài TheDocAI

**Phiên bản:** 1.0, ngày 16/11/2026, Asia/Bangkok.

**Phạm vi:** mô tả đề tài sau đợt nâng cấp giao diện, hợp nhất Chat và phát triển Agent riêng/nhóm Agent; không phải báo cáo kết quả thực nghiệm mới.

## 1. Thông Tin Và Mốc Phiên Bản

**Tên đề tài đang sử dụng:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.

**Tên sản phẩm:** TheDocAI.

**Nhóm thực hiện:** Đặng Thùy Vân - 52300082; Hoàng Công Tài Thế - 52300065.

**Giảng viên hướng dẫn:** TS. Lê Văn Vang.

**Cách diễn đạt ngắn cho sản phẩm:** TheDocAI là nền tảng trợ lý học tập dựa trên bằng chứng, kết hợp Chat thống nhất, Agent chuyên môn hóa, cộng tác nhóm Agent và Sổ tay theo ngữ cảnh.

Giữ tên đề tài đang sử dụng để bảo toàn ba trọng tâm: đa tác tử tự chủ, phân tích đa phương thức và hỗ trợ quyết định học tập cá nhân. Cách diễn đạt ngắn không phải quyết định đổi tên đã đăng ký hoặc xác nhận của giảng viên.

Theo mốc nhóm xác nhận ngày 16/11/2026, báo cáo giữa kỳ V6 và bản mô tả cũ được dùng làm tài liệu nền trước đợt nâng cấp sản phẩm đang thực hiện: đổi FE, bỏ cách lựa chọn ba mode nguồn và thêm Agent riêng/nhóm Agent. Một số ghi chú chuyển tiếp trong tài liệu cũ không làm V6 trở thành bản mô tả đầy đủ của hệ thống sau đợt nâng cấp này.

Tài liệu mới kế thừa mục 8 của `docs/reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md` và đối chiếu với plan revision 3.13. Không sửa, thay số liệu hoặc ghi đè bản V6, protocol và receipt lịch sử. Đây là bản mô tả đề tài mới, không phải bản báo cáo giữa kỳ V7.

## 2. Mô Tả Tóm Tắt Dùng Cho Đề Cương Hoặc ELIT

Đề tài phát triển TheDocAI, một hệ thống trợ lý học tập theo kiến trúc AI đa tác tử tự chủ có kiểm soát, hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân dựa trên bằng chứng. Học liệu được tổ chức theo không gian học tập, xử lý thành các biểu diễn phục vụ truy hồi và giữ thông tin xuất xứ, phiên bản cùng vị trí nguồn. Hệ thống hướng tới kết hợp văn bản, hình ảnh, bảng dữ liệu và nội dung phiên âm có mốc thời gian để phục vụ hỏi đáp, đối chiếu, giải thích và xây dựng sản phẩm học tập.

Sản phẩm được tổ chức thành bốn bề mặt tương tác: Chat thường, Agent riêng, nhóm Agent và Trợ lý Sổ tay. Chat cung cấp một trải nghiệm mặc định thống nhất, không yêu cầu người dùng lựa chọn giữa ba mode nguồn. Agent riêng bổ sung chuyên môn, chỉ dẫn, kỹ năng, công cụ và bộ nhớ theo phạm vi được cấp phép. Nhóm Agent bổ sung trưởng nhóm, giao việc và tổng hợp kết quả công khai có nguồn gốc. Trợ lý Sổ tay hỗ trợ nội dung trang và hoạt động học tập liên quan, không tự sửa trang hoặc tự mở rộng dữ liệu được truy cập.

Định hướng kiến trúc là sử dụng chung các năng lực nền tảng như gọi mô hình, truy hồi học liệu, quản lý ngữ cảnh, kiểm chứng, công cụ và xử lý đa phương thức; khác biệt giữa các bề mặt chủ yếu nằm ở phạm vi dữ liệu, quyền hành động, mức tự chủ và cách tương tác. Việc dùng chung lõi không đồng nghĩa chia sẻ mọi lịch sử, bộ nhớ hoặc quyền truy cập. Các năng lực chưa nối adapter được giữ trong mục tiêu phát triển, không được trình bày như chức năng đã hoàn thành.

Đối với yêu cầu nhiều bước, Agent có thể lựa chọn hành động, gọi công cụ hoặc phối hợp thành viên trong giới hạn quyền, thời gian và ngân sách chung. Kết quả dựa trên tài liệu phải giữ trích dẫn phù hợp; khi nguồn thiếu, trợ lý được định hướng tiếp tục hỗ trợ bằng giải thích, phương pháp hoặc ví dụ phù hợp, nhưng không bịa dữ kiện riêng, nguồn trích dẫn hoặc thông tin thời sự chưa được xác minh. Nhánh cá nhân hóa sử dụng quan sát học tập có nguồn để hỗ trợ lựa chọn hoạt động ôn tập và kế hoạch, không coi ký ức hội thoại là kết luận về năng lực người học.

Nghiên cứu đánh giá riêng tác động của bằng chứng đa phương thức, kiểm chứng, phối hợp Agent và ngữ cảnh nhiều lượt đến chất lượng, mức hoàn thành nhiệm vụ và chi phí. Đối sánh sử dụng mô hình, dữ liệu, quyền và tổng ngân sách có thể so sánh; các kết quả lịch sử, kiểm thử kỹ thuật, mục tiêu chưa hoàn tất và hiệu quả học tập cần nghiên cứu được phân biệt rõ.

## 3. Bối Cảnh Và Vấn Đề Cần Giải Quyết

Trong một môi trường học tập số, dữ liệu không chỉ là các đoạn văn độc lập. Người học cần liên hệ bài giảng, bảng số liệu, hình minh họa, ghi chú và các lượt trao đổi trước đó. Một hệ thống chỉ tìm đoạn gần nghĩa rồi sinh câu trả lời có thể bỏ sót quan hệ giữa nguồn, đọc sai cấu trúc bảng hoặc quên ràng buộc đã thống nhất.

Việc thêm nhiều Agent cũng không tự giải quyết vấn đề. Nếu các thành viên không có ngữ cảnh công khai nhất quán, sử dụng nhầm nguồn hoặc lặp lại kết luận chưa kiểm chứng, nhóm có thể chậm và sai hơn một Agent mạnh. Vì vậy, trọng tâm là tổ chức phối hợp có mục tiêu, bảo toàn bằng chứng và kiểm soát chi phí, không phải tăng số lượng Agent xuất hiện trên giao diện.

Sau đợt nâng cấp, bài toán còn đặt ra yêu cầu nhất quán giữa nhiều bề mặt. Cùng một nguồn và mô hình được phép không nên dẫn tới suy giảm chất lượng chỉ vì người dùng chuyển từ Chat sang Agent hoặc Sổ tay. Tuy nhiên, tăng khả năng hỗ trợ không được làm mất ranh giới quyền truy cập, ký ức riêng và quyền đồng ý của người dùng.

Các vấn đề nghiên cứu và kỹ thuật chính gồm:

- Truy hồi và sử dụng đúng bằng chứng văn bản, ảnh, bảng và nội dung có định vị.
- Phân biệt dữ kiện được nguồn hỗ trợ với phần giải thích chung khi học liệu thiếu.
- Lựa chọn khi nào dùng một Agent, khi nào cần cộng tác và kiểm chứng bổ sung.
- Duy trì ngữ cảnh nhiều lượt mà không nạp toàn bộ lịch sử hoặc trộn dữ liệu giữa các phạm vi.
- Hỗ trợ quyết định học tập từ quan sát có nguồn, không suy ra năng lực từ lời kể đơn thuần.
- Đánh giá lợi ích thực tế cùng chi phí, lỗi và giới hạn, thay vì đồng nhất giao diện phong phú với đóng góp khoa học.

## 4. Mục Tiêu

### 4.1. Mục Tiêu Tổng Quát

Xây dựng và đánh giá một hệ thống AI đa tác tử hỗ trợ học tập dựa trên bằng chứng, sử dụng lõi năng lực chung cho Chat, Agent riêng, nhóm Agent và Trợ lý Sổ tay; kết hợp phân tích học liệu đa phương thức, quản lý ngữ cảnh theo phạm vi, phối hợp có kiểm soát và hỗ trợ quyết định học tập cá nhân trong giới hạn quyền cùng ngân sách thực thi.

### 4.2. Mục Tiêu Cụ Thể

1. Tổ chức học liệu và bằng chứng có định danh, phiên bản, loại dữ liệu và vị trí nguồn để có thể truy hồi, kiểm chứng và mở lại.
2. Duy trì một Chat mặc định có thể xử lý câu hỏi có nguồn, thiếu một phần nguồn hoặc chủ yếu cần kiến thức chung, không khôi phục ba mode nguồn cũ.
3. Phát triển Agent độc lập có cấu hình và định danh rõ ràng, công cụ được cấp phép, kỹ năng gắn phiên bản và bộ nhớ riêng.
4. Phát triển môi trường nhóm có trưởng nhóm, giao việc, trao đổi kết quả và tổng hợp theo nhu cầu; không bắt buộc mọi thành viên tham gia mọi câu hỏi.
5. Tái sử dụng năng lực nền tảng giữa các bề mặt, đồng thời bảo toàn lịch sử, quyền, bộ nhớ và cơ chế công bố theo đúng miền.
6. Nối ngữ cảnh, truy hồi và kiểm chứng phù hợp cho Sổ tay theo phạm vi trang; thao tác sửa/chèn nội dung phải do người dùng lựa chọn rõ ràng.
7. Quản lý ngữ cảnh gần, tóm tắt, lịch sử liên quan và ký ức dài hạn có nguồn gốc; hỗ trợ sửa, thu hồi và hết hạn mà không dùng dữ liệu đã mất hiệu lực.
8. Hỗ trợ lựa chọn hoạt động học tập từ mục tiêu, thời gian và quan sát học có nguồn; giữ phê duyệt đối với hành động cần đồng ý.
9. Xây dựng đối sánh có kiểm soát để xác định điều kiện mà đa tác tử, kiểm chứng và memory đem lại lợi ích so với Chat hoặc một Agent mạnh.

Các mục tiêu là phạm vi đề tài. Trạng thái hiện thực tại ngày lập được tách riêng ở mục 16.

## 5. Đối Tượng, Đầu Vào Và Đầu Ra

### 5.1. Đối Tượng Sử Dụng Và Nghiên Cứu

Người dùng mục tiêu là người học làm việc với học liệu trong workspace, có nhu cầu hỏi đáp, ghi chú, ôn tập và thực hiện nhiệm vụ nhiều bước. Đối tượng nghiên cứu là quá trình thu thập bằng chứng, phối hợp, kiểm chứng, gợi nhớ ngữ cảnh và lựa chọn hành động học tập; không phải huấn luyện một mô hình nền mới.

### 5.2. Đầu Vào

- Câu hỏi hoặc mục tiêu học tập, yêu cầu đầu ra và ràng buộc thời gian.
- Nguồn học liệu được phép sử dụng và lựa chọn nguồn hiện hành.
- Chủ thể đã xác thực, workspace và phạm vi hội thoại, Agent, nhóm hoặc trang.
- Lịch sử thuộc nhánh hợp lệ, các tóm tắt còn nguồn gốc và ký ức được phép gợi nhớ.
- Quan sát học tập, mục tiêu và hồ sơ người học khi nhiệm vụ cần cá nhân hóa.
- Mô hình, công cụ, kỹ năng, giới hạn tài nguyên và trạng thái đồng ý tương ứng.

### 5.3. Đầu Ra

- Câu trả lời hoặc giải thích phù hợp với yêu cầu, có trích dẫn cho dữ kiện lấy từ nguồn khi cần.
- Bằng chứng có xuất xứ và vị trí, cùng trạng thái kiểm chứng trong phạm vi đã đánh giá.
- Đóng góp của từng Agent, kết quả tổng hợp và tệp/sản phẩm được tạo nếu có quyền.
- Đề xuất học tập có lý do và nguồn quan sát, phân biệt với hành động đã được chấp thuận hoặc đã thực hiện.
- Dấu vết sự kiện thực thi, trạng thái, số liệu mô hình/token/thời gian và lỗi theo đúng lượt.
- Ứng viên ký ức hoặc cập nhật ngữ cảnh theo policy, không tự biến mọi câu trả lời thành sự thật dài hạn.

Không lưu hoặc công khai chuỗi suy nghĩ nội bộ như một loại bằng chứng nghiên cứu. Dấu vết công khai là hành động, trạng thái và kết quả được phép công bố.

## 6. Bốn Bề Mặt Tương Tác

### 6.1. Chat Thường

Chat là điểm vào đa năng và chuẩn tham chiếu về trải nghiệm, khả năng hiểu yêu cầu, ngữ cảnh và chất lượng trả lời. Người dùng không phải chọn chỉ tài liệu, chỉ AI hoặc tài liệu kết hợp AI. Hệ thống lựa chọn năng lực cần dùng theo yêu cầu, nguồn được phép và policy hiện hành.

Khi có nguồn phù hợp, dữ kiện được gắn với bằng chứng và citation thật. Khi nguồn thiếu, trợ lý có thể giúp bằng kiến thức chung, hướng dẫn giải quyết hoặc ví dụ giả định; không được đoán số liệu riêng hoặc gắn citation sai. Một câu đơn giản không phải chạy toàn bộ workflow nghiên cứu.

### 6.2. Agent Riêng

Agent riêng là trợ lý được chuyên môn hóa bằng định danh, chỉ dẫn, lựa chọn mô hình, phong cách, kỹ năng, công cụ, nguồn và bộ nhớ được cấp phép. Mỗi lượt thực thi có danh tính và trạng thái riêng; không phải một câu trả lời duy nhất bị chia thành nhiều tên tác giả.

Mục tiêu là Agent kế thừa chất lượng và năng lực nền tảng của Chat, rồi bổ sung khả năng làm việc theo chuyên môn và hành động nhiều bước. Việc một Agent cụ thể không được tạo ảnh hoặc tìm web là quyết định cấp quyền khi adapter đã có, khác với tình trạng nền tảng chưa nối adapter. Agent không mặc nhiên thông minh hơn chỉ vì được đặt vai trò chuyên gia.

### 6.3. Nhóm Agent

Nhóm là môi trường cộng tác có trưởng nhóm và các thành viên được cấu hình. Trưởng nhóm có thể nhận yêu cầu, giao phần việc khi cần, theo dõi kết quả công khai và tổng hợp. Thành viên được sử dụng chỉ dẫn cùng công cụ của chính mình trong phạm vi cho phép; không nhận toàn bộ lịch sử riêng hoặc ký ức riêng của người khác.

Ngữ cảnh nhóm gồm mục tiêu, các lượt trao đổi công khai, đóng góp đã công bố, yêu cầu giao việc, kết quả, tệp và mục được ghim. Cần giữ liên kết tác giả, lượt chạy, exchange và quan hệ trả lời. Trạng thái đã xuất bản không đồng nghĩa nhiệm vụ ngoài thực tế đã hoàn thành hoặc quyết định đã được người dùng xác nhận.

Mỗi đóng góp đã hoàn tất có thể hiển thị nguồn, số liệu và thao tác riêng mà không chờ trưởng nhóm trả lời xong. Trạng thái đang xử lý phản ánh Agent thực sự hoạt động, không tạo hiệu ứng nhiều người suy nghĩ giả. Câu hỏi đơn giản có thể chỉ do một thành viên xử lý.

### 6.4. Trợ Lý Sổ Tay

Trợ lý Sổ tay làm việc theo trang, nội dung đang chọn và các lượt trao đổi thuộc trang đó. Năng lực mục tiêu gồm giải thích, viết lại, tóm tắt, đối chiếu nguồn, tìm dẫn chứng và tạo hoạt động ôn tập theo nội dung đang học.

Mặc định không tự gọi nhóm, tìm Internet, chia sẻ ký ức cá nhân hoặc sửa nội dung trang. Các mở rộng này cần thao tác yêu cầu rõ, adapter và policy tương ứng. Chèn lời đáp vào trang là một hành động riêng; trang đã thay đổi phải được kiểm lại trước khi chèn. Không tạo hội thoại Chat ẩn chỉ để tái sử dụng code.

Nguyên tắc chung là tương đương về chuẩn chất lượng, khác quyền và mức tự chủ. Đây là mục tiêu sản phẩm, chưa phải kết luận đã đạt trên cả bốn bề mặt.

## 7. Kiến Trúc Và Lõi Năng Lực Chung

```text
Chat / Agent rieng / Nhom Agent / Tro ly So tay
                       |
Adapter theo mien va pham vi du lieu
                       |
Nang luc chung: Model, Context, RAG, Vision, Tools, Study, Research, Verification
                       |
Policy, ACL, grants, consent, budgets va kiem tra truoc cong bo
                       |
TurnRuntime, PostgreSQL, pgvector, Redis, storage, queues, monitoring
```

Sơ đồ thể hiện trách nhiệm, không áp đặt mọi lượt chạy qua tất cả thành phần. Các kiểm tra quyền và phạm vi diễn ra trước truy cập, gọi công cụ, hành động và công bố.

`TurnRuntime` dùng chung nguyên tắc gọi mô hình, tôn trọng model được chọn, thời hạn và hủy chờ. `ContextService` dùng chung cơ chế chọn ngữ cảnh ở các adapter đã nối. Các kho lịch sử và memory không bị hợp thành một singleton dùng toàn cục.

Chat, workflow nghiên cứu, Agent độc lập và Sổ tay tiếp tục sở hữu các điều kiện lưu/công bố của miền: giao dịch, chống lặp, kiểm revision, Edit, hủy và xác nhận kết quả. Không gọi lồng toàn bộ ChatPipeline như một công cụ của chính Agent chỉ để có đủ chức năng.

Registry mô tả capability và tool hợp lệ. Quyền hành động phải được kiểm từ cấu hình đã lưu, ACL, grant, giới hạn tác vụ và consent/approval khi cần. Readiness catalog chỉ nói adapter đã nối đến đâu; nó không chứng minh user có quyền, provider có quota hoặc câu trả lời sẽ đúng.

## 8. Học Liệu, Đa Phương Thức Và Bằng Chứng

Học liệu được tiếp nhận, chuẩn hóa, chia nhỏ, lập chỉ mục và giữ liên kết với bản gốc. Phân tích đa phương thức phải bảo toàn thông tin phù hợp: văn bản, pixel ảnh khi cần, hàng/cột/đơn vị của bảng và timestamp của phiên âm.

Truy hồi có thể sử dụng vector, lexical, graph và chỉ mục chuyên biệt, sau đó hợp nhất và chọn bằng chứng trong giới hạn. Việc tìm được một đoạn gần nghĩa không tự chứng minh đủ đáp án hoặc toàn tài liệu không có thông tin khác.

Hợp đồng bằng chứng cần giữ identity, nguồn, phiên bản, modality và locator phù hợp như trang, bbox, sheet/cell hoặc khoảng thời gian. Citation công bố phải liên kết đến nguồn thật còn được phép đọc, không lấy điểm tương đồng làm xác suất đúng.

Audio/YouTube khai thác qua phiên âm không được gọi là hiểu waveform hoặc video liên tục. Tạo ảnh/video đầu ra không chứng minh đã có khả năng phân tích native media đầu vào. Năng lực từng tuyến còn phụ thuộc adapter và model; không khẳng định Chat, Agent và Sổ tay đã đồng loạt hỗ trợ mọi modality.

## 9. Chính Sách Trả Lời Và Kiểm Chứng

Chat mặc định thống nhất phải phân biệt nguồn hỗ trợ đủ, hỗ trợ một phần, không liên quan, mâu thuẫn và lỗi truy hồi. Không biến lỗi dịch vụ thành kết luận kho tài liệu không có dữ liệu.

Các nguyên tắc chính:

- Giữ các dữ kiện đã được kiểm chứng khi có thể trả lời từng phần; không từ chối toàn bộ chỉ vì một ý còn thiếu.
- Cho phép hỗ trợ khái niệm, phương pháp và ví dụ ngoài phần nguồn, nhưng không trình bày như dữ kiện riêng đã có trong tài liệu.
- Không bắt buộc nhãn hoặc câu dẫn cứng cho kiến thức bổ trợ; cách diễn đạt phải tự nhiên và không gây hiểu nhầm nguồn gốc.
- Không bịa mã tài liệu, số liệu riêng, danh tính, citation hoặc thông tin thời sự khi chưa có căn cứ.
- Mỗi Agent chịu kiểm chứng phần công bố và citation của mình; lời của Agent khác không tự thành bằng chứng mới.
- File được tạo và lời giải thích của cùng một lượt được tổ chức thành một delivery; xác nhận tạo file không cần citation giả nếu không đưa ra dữ kiện học liệu.
- Cơ chế tìm web không tự được bật vì nguồn nội bộ yếu. Nguồn công khai cần policy, quyền và consent phù hợp.
- Critic và các điểm grounding là công cụ đánh giá có sai số; không tuyên bố toàn bộ nội dung đã được xác minh tuyệt đối.

Khái niệm đúng theo nguồn cần được tách với đúng theo kiến thức chung trong cả sản phẩm và thực nghiệm. Chức năng bổ trợ hữu ích không được dùng để lách một yêu cầu chỉ kiểm chứng theo nguồn.

## 10. Ngữ Cảnh Và Bộ Nhớ Theo Phạm Vi

| Lớp dữ liệu | Vai trò | Ranh giới |
|---|---|---|
| Lịch sử gần | Giữ mạch hỏi đáp hiện hành | User/workspace/room hoặc page |
| Rolling summary và lượt cũ liên quan | Khôi phục bối cảnh trong budget | Nguồn gốc còn hợp lệ; không lấy nhánh tương lai khi Edit |
| Ký ức semantic dài hạn | Ghi nhớ thông tin bền vững phù hợp | Đúng owner/Agent/nhóm, policy duyệt và retention |
| Operational group context | Mục tiêu, công việc, public work, pins và files | Chỉ dữ liệu công khai được phép trong nhóm |
| Learner state | Tổng hợp quan sát học có nguồn | Không đồng nhất với memory hội thoại |

Ngữ cảnh vận hành được dựng từ lịch sử và dữ liệu đã commit; không cần người dùng duyệt từng câu hoặc từng mục tóm tắt. Ký ức suy ra để dùng lâu dài cần policy riêng; không tự biến phát biểu của model thành fact đã được xác nhận.

Agent riêng có thể dùng bộ nhớ đúng Agent/owner/workspace khi có quyền. Nhóm không tự cộng memory riêng của mọi thành viên hoặc sao chép personal Memori vào kho chung. Ở trạng thái hiện tại, danh tính nhóm gắn với room đã cấu hình, chưa phải namespace chung xuyên mọi phòng có cùng thành viên.

Ký ức và ngữ cảnh được cung cấp phải có nguồn gốc, revision hoặc hash phù hợp để kiểm lại khi dữ liệu gốc bị sửa/xóa/thu hồi. Sửa memory cần tránh mất cập nhật; xóa và hết hạn phải có tác dụng với các lượt tiếp theo cũng như điều kiện công bố của lượt đang sử dụng.

Mục tiêu nâng cao gồm semantic recall/index theo scope, consolidation/merge, graph recall và đánh giá hội thoại dài. Không gọi toàn bộ gói memory đã hoàn thành chỉ vì đã có recent history, một summary hoặc tìm kiếm chuỗi.

## 11. Agent, Công Cụ, Kỹ Năng Và Mức Tự Chủ

Agent riêng/nhóm sử dụng mô hình để lựa chọn hành động hợp lệ như trả lời, hỏi lại, gọi công cụ, đọc skill hoặc giao việc. Mỗi hành động phải có input hợp lệ, scope, grant và budget; kỹ năng Markdown không tự cấp quyền hoặc cho phép thực thi mã tùy ý.

Công cụ có thể phục vụ truy hồi nguồn, đọc thông tin người học, quản lý memory và tạo tệp trong phạm vi đã nối. Những năng lực như Study tool calling đầy đủ, export nhiều định dạng, Vision cho actor hoặc full Research cần adapter và kiểm chứng riêng trước khi bật.

Mức tự chủ là tự chọn bước trong một tập hành động có giới hạn, không phải quyền làm mọi việc hoặc tự tiếp tục vô hạn. Độ sâu giao việc, số tool call, token, thời gian và chi phí của cả root và các peer cần được kiểm soát chung. Việc hỏi người dùng rồi kết thúc một lượt không được mô tả thành durable wait/resume nếu cơ chế đó chưa có.

Workflow nghiên cứu P0-P3 cũ vẫn có vai trò đối chứng và thực thi có cấu trúc: điều phối, bằng chứng, Critic và learner khi cần. Agent độc lập không bị buộc đóng vai trong DAG bốn bước cố định. Hai cơ chế có thể dùng chung core service, nhưng khác quyền, trạng thái và logic điều phối; không gán kết quả đo của cơ chế này cho cơ chế kia.

## 12. Học Tập, Sổ Tay Và Quyết Định Cá Nhân

Hệ thống kết nối hỏi đáp với các sản phẩm học tập như tóm tắt, hướng dẫn học, khái niệm chính, FAQ, quiz, flashcard, đề thi thử, tình huống, sơ đồ tư duy, bảng ý tưởng, đối chiếu nguồn, đọc có chú giải, kế hoạch học, kịch bản âm thanh, đề cương ôn thi và bài học ngắn.

Một nút tạo Study trong Chat hoặc Sổ tay có thể mở executor Study riêng. Điều này không có nghĩa mọi Agent đã được cấp đủ tool để tự gọi toàn bộ tác vụ. Tạo nội dung, xem nội dung, làm bài, ghi nhận observation và đánh giá hiệu quả là các bước khác nhau.

Nhánh quyết định cá nhân khai thác mục tiêu, giới hạn thời gian và quan sát có nguồn để chọn hoạt động phù hợp. Bài quiz được máy chủ chấm và flashcard tự đánh giá cần được phân biệt. Khi hồ sơ ít dữ liệu hoặc khác chủ đề, ưu tiên chẩn đoán thay vì khẳng định điểm yếu.

Memory giúp duy trì sở thích và ràng buộc trao đổi, nhưng không thay thế bằng chứng về mức thành thạo. Mức confidence, priority hoặc expected benefit theo heuristic không phải xác suất lợi ích học tập đã hiệu chuẩn. Khẳng định tăng điểm hoặc learning gain cần thiết kế đánh giá người học phù hợp, không suy ra từ tỷ lệ tuân thủ policy.

## 13. Đóng Góp Của Đề Tài

### 13.1. Đóng Góp Thiết Kế Và Hiện Thực

1. Tích hợp một lõi năng lực AI có thể tái sử dụng qua Chat, Agent riêng, nhóm và Sổ tay, đồng thời giữ ranh giới dữ liệu, quyền và điều kiện công bố theo miền.
2. Tổ chức Agent độc lập và cộng tác có định danh, công cụ/kỹ năng/bộ nhớ được cấp phép, kết quả từng thành viên và ngân sách chung có thể truy vết.
3. Kết hợp bằng chứng đa phương thức có định vị với kiểm chứng claim/citation và xử lý nguồn yếu theo hướng giữ phần có căn cứ, hỗ trợ phần còn thiếu mà không giả nguồn.
4. Tổ chức ngữ cảnh theo lớp và theo phạm vi, tách operational context, semantic memory và learner state; hỗ trợ kiểm tra mất hiệu lực khi dữ liệu thay đổi.
5. Kết nối phân tích học liệu với hoạt động học và quyết định cá nhân có nguồn gốc cùng điều kiện phê duyệt.

Đây là đóng góp tích hợp hệ thống cần được kiểm chứng theo mức hiện thực. Không coi OCR, ASR, embedding, các thư viện nền hoặc việc tham khảo DeepTutor/OpenAgents/xiajiao là thuật toán mới do nhóm phát minh. Việc kế thừa phải giữ attribution và điều kiện giấy phép tương ứng.

### 13.2. Đóng Góp Nghiên Cứu Cần Chứng Minh

Đề tài khảo sát điều phối dựa trên bằng chứng và ngữ cảnh có phạm vi: khi nào một Agent đủ, khi nào giao việc và kiểm chứng độc lập đem lại cải thiện đáng kể so với chi phí tăng thêm. Kết quả mong đợi là xác định điều kiện có lợi và có hại của các cơ chế, không đặt trước kết luận nhóm luôn thắng.

Các đóng góp thực nghiệm cần chỉ ra ảnh hưởng riêng của kênh đa phương thức, Critic/truy hồi sửa sai, cộng tác và context/memory. Đánh giá cá nhân hóa vẫn tách thành trạng thái học, ràng buộc quyết định và chất lượng hành động. Không nhận đã có hiệu quả sư phạm khi mới kiểm đúng quy tắc.

Thay FE, tổ chức menu, tăng số màn hình hoặc thêm nhiều avatar là cải tiến sản phẩm. Giá trị nghiên cứu phải đến từ cơ chế được mô tả rõ, đối chứng đủ mạnh và kết quả đo có thể tái lập, không từ số lượng tính năng.

## 14. Câu Hỏi Nghiên Cứu

| Mã | Câu hỏi cập nhật | Phép đánh giá |
|---|---|---|
| RQ1 | Bằng chứng đa phương thức và lựa chọn kênh giúp retrieval/QA ra sao so với biểu diễn text chung? | Recall/Hit, đáp án và citation; phân nhóm modality |
| RQ2 | Kiểm chứng và sửa sai có giảm claim không được hỗ trợ mà không từ chối quá mức hoặc mất phần đúng? | Precision/Recall/F1, false refusal, supported-claim retention và completeness |
| RQ3 | Một Agent, workflow cố định và nhóm cộng tác khác nhau thế nào ở nhiệm vụ nhiều bước trong ngân sách so sánh được? | Task success, artifact đúng, lỗi giao việc, token/cost và latency |
| RQ4 | Quan sát học có nguồn và policy hỗ trợ quyết định theo chủ đề/thời gian/approval đến mức nào? | Replay learner state, policy compliance và review hành động độc lập |
| RQ5 phụ | Ngữ cảnh phân lớp và memory có nguồn gốc giúp tiếp nối tác vụ dài mà không trộn scope hoặc dùng dữ kiện lỗi thời như thế nào? | Recall/precision ngữ cảnh, kết quả tác vụ, stale-memory use và lỗi cách ly |

RQ1-RQ4 giữ liên hệ với ba trọng tâm của mô tả cũ. RQ5 là nhánh bổ sung hỗ trợ RQ3, cần giới hạn phạm vi khi thống nhất với giảng viên để không biến đề tài thành đánh giá mọi tính năng của một nền tảng tổng quát.

## 15. Dữ Liệu, Đối Sánh Và Thực Nghiệm

### 15.1. Dữ Liệu Kế Thừa Và Bổ Sung

| Nguồn | Phạm vi kế thừa | Cách dùng trong phiên bản mới |
|---|---|---|
| MultiModalQA | 140 câu dev và phép đo retrieval candidate-scoped trong V6 | Giữ kết quả lịch sử; mở rộng retrieval/QA theo protocol mới và năng lực thực hỗ trợ |
| RAGTruth | 30 response QA test trong lượt Critic lịch sử | Giữ metric/nhãn gốc; đo lại version mới trên selection phù hợp, không gọi tập đã tune là test chưa thấy |
| Cognitive Tutor example | 16.857 tương tác, 587 người học trong protocol bổ sung | Đo learner-state prediction; không dùng làm nhãn hành động học tối ưu |
| 32 tình huống đặc tả | Bộ development kiểm topic/time/action/approval | Dùng regression; bổ sung ca chưa dùng điều chỉnh và review độc lập cho kết luận mới |
| Tác vụ hội thoại/cộng tác đề xuất | Chưa phải benchmark đã xây xong | Đánh giá nhiều lượt, phối hợp, nguồn thay đổi, memory và sản phẩm tạo ra |

Bộ bổ sung cần mô tả nguồn được phép, dữ kiện tham chiếu, kết quả chấp nhận, hành động cần đồng ý và điều kiện không được thực hiện. Ví dụ là đối chiếu hai học liệu, lập kế hoạch và tạo file, sau đó thay mục tiêu hoặc thu hồi một nguồn để kiểm khả năng tiếp nối đúng.

Mẫu do AI hỗ trợ soạn không được gọi là nhãn chuyên gia. Chia dữ liệu theo nguồn, người học, hội thoại hoặc họ tác vụ phù hợp; tránh coi nhiều biến thể cùng template là các quan sát độc lập. Không dùng tài liệu cá nhân thật để công khai benchmark khi chưa có quyền và ẩn danh phù hợp.

### 15.2. Đối Sánh Kiến Trúc

Các nhóm đối sánh dự kiến gồm Direct LLM/RAG cơ bản theo protocol cũ, Hybrid RAG mạnh, workflow Evidence-Critic P3 cố định, một Agent độc lập có tools và nhóm Agent cộng tác có chọn lọc. Tên cấu hình và adapter runner mới cần được khóa trước inference; tài liệu này không tuyên bố các nhóm đó đã chạy đủ.

Để đo riêng tác động cộng tác, so một Agent mạnh với nhóm có cùng năng lực, nguồn và dữ kiện ngữ cảnh được phép. Không để nhóm được thêm model mạnh, nguồn rộng hoặc memory nhiều hơn rồi gán toàn bộ chênh lệch cho số Agent. So sánh toàn hệ thống và khảo sát loại bỏ thành phần phải được trình bày riêng.

Các biến cần giữ hoặc báo rõ gồm model thực dùng, prompt/version, temperature, nguồn/corpus/index, grants, policy kiểm chứng, công cụ, tổng token/tool/time budget của root cùng peer, cache và lỗi provider. Giới hạn tổng không được nhân theo số thành viên.

Khảo sát thành phần có thể tắt delegation, giảm shared context hoặc bỏ một cơ chế nghiên cứu trong môi trường đánh giá cô lập. Không vô hiệu hóa ACL, cách ly hoặc điều kiện an toàn trên sản phẩm đang phục vụ. Không cần chạy mọi tổ hợp; chọn phép kiểm trả lời trực tiếp RQ.

### 15.3. Chỉ Số Và Quy Tắc Chấm

- Retrieval: Recall@k, Hit@k, các chỉ số ranking và phân nhóm modality phù hợp.
- QA: đáp án theo scorer phù hợp, correctness, completeness và mức giữ lại dữ kiện được hỗ trợ.
- Citation: đúng nguồn/locator và hỗ trợ đúng claim; không chỉ đếm số citation.
- Nguồn yếu: đúng phần có nguồn, không bịa phần thiếu, false refusal và mức hữu ích của trợ giúp bổ sung.
- Agent/nhóm: hoàn thành nhiệm vụ, chất lượng file/sản phẩm, giao việc đúng, lặp việc, lỗi tool và điều kiện kết thúc.
- Context/memory: gợi nhớ liên quan, dùng đúng phạm vi, cập nhật/thu hồi có hiệu lực và không lấy dữ kiện tương lai.
- Learner: prediction/calibration, tuân thủ ràng buộc và review hành động; không trộn thành điểm learning gain.
- Hiệu năng: model/tool calls, input/output token, tổng cost ước tính hoặc usage thật và latency; công bố rõ cách đo.

Phần trả lời dựa trên học liệu và phần giải thích chung phải được chấm tách khi task cho phép bổ trợ. Trong phép kiểm RAGTruth, vẫn giữ định nghĩa hỗ trợ theo nguồn và gold rule của protocol; không thay nhãn để làm đẹp điểm của policy sản phẩm mới.

Đánh giá chất lượng cần nguồn chấm độc lập và rubric trước inference. Chính Critic của hệ thống không phải gold judge. Báo lỗi, từ chối, mẫu bị loại và điều kiện model mismatch; không chỉ chọn output thành công. Kết quả sử dụng test đã xem phải được gắn đúng phạm vi hậu kiểm/regression.

### 15.4. Ranh Giới Kết Luận

Một Agent có cùng model/tools có thể tốt hơn nhóm ở câu đơn giản hoặc tác vụ khó phân rã. Nhóm chỉ có thể được kết luận có lợi trên phạm vi đã đo với đánh đổi được báo rõ. Số unit test, UI giống nhau hoặc việc chia một phản hồi thành nhiều vai không chứng minh hiệu quả đa tác tử.

Các phép đo tháng 10 và trong V6 vẫn thuộc version, dữ liệu và thiết lập khi đó. Runner P0-P3 cũ không tự đo Agent độc lập/nhóm mới. Benchmark chất lượng mới phải khóa cả method lẫn adapter thực thi; không thay timestamp hoặc tên cấu hình của receipt cũ.

## 16. Trạng Thái Hiện Thực Tại Ngày 16/11/2026

| Hạng mục | Đã có trong lát cắt hiện tại | Phần chưa được xem là hoàn tất |
|---|---|---|
| Giao diện và Chat | FE mới, một Chat mặc định; không còn selector ba mode nguồn | Không suy mọi flow hoặc model đều đã nghiệm thu |
| Agent riêng | Cấu hình, định danh, model, skills/tools, delivery và file Markdown theo quyền | Vision/image generation, Study tool calling và export đầy đủ cho actor |
| Nhóm Agent | Coordinator, giao việc, public work, nguồn/metrics/thao tác riêng từng delivery | Full task board/state management và mọi workflow hợp tác mở rộng |
| Runtime | Lõi gọi mô hình chung, scope và cơ chế thực thi/publication theo miền | Chưa phải một policy control plane đồng nhất mọi năng lực |
| Context/memory | ContextService cho Chat/actors, summary kiểm lineage, old-episode recall có budget; approved recall theo grant | Extraction/merge/index/graph nâng cao và paired long-memory benchmark |
| Sổ tay | Trợ lý theo trang, history riêng, chèn có xác nhận và 16 Study cards qua executor riêng | Page-scoped RAG/verification/rolling-summary/memory parity với Chat |
| Nguồn yếu | Gate nguồn và trợ giúp tự nhiên trên text Chat/actors; citation từng delivery | Vẫn còn ca partial Chat mất dữ kiện đúng khi catalog gộp claim; chưa paired acceptance đầy đủ |
| Capability discovery | Readiness catalog đọc từ server; UI chặn media chưa nối | Readiness không cấp quyền; web/full Research chưa tự trở thành khả dụng |
| Kiểm thử | Receipt kỹ thuật và browser có phạm vi; dữ liệu lỗi được giữ | Chưa chạy lại đủ 644 mục hoặc chứng minh mọi surface ngang nhau |

Plan revision 3.13 ghi hoàn tất CAP26-01/02 trong phạm vi readiness; CAP26-03..08 còn mở. Phần memory đã chốt MEM26-P0..P2, còn các phần nâng cao của MEM26-P3..P5. Không dùng bảng mô tả mục tiêu thay cho các trạng thái này.

Lát cắt capability gần nhất có 212 test backend, 166 unit FE, 76 kiểm browser và 15 smoke đạt theo báo cáo tương ứng. Đây không phải số mẫu nghiên cứu độc lập và không được cộng thành bằng chứng Agent thông minh hơn. Browser đọc hội thoại QA đã lưu, có fault injection một GET và không phát sinh lượt model mới trong đợt đó.

## 17. Phạm Vi, Giới Hạn Và Yêu Cầu An Toàn

- Tập trung học liệu và hỗ trợ người học, không chuyển mục tiêu thành nền tảng tự động hóa mọi nghiệp vụ.
- Không tự động có quyền hành động bên ngoài, tìm web, ghi file, tạo ảnh hoặc gọi Agent chỉ vì có capability trong nền tảng.
- Không suy quyền từ prompt, skill, memory, tên nhóm hoặc cấu hình do client tự khai.
- Không chia sẻ lịch sử riêng, ký ức riêng hoặc dữ liệu cá nhân sang nhóm/trang khác ngầm định.
- Không khẳng định semantic memory, graph hoặc context-window packing đã hoàn chỉnh ở mọi adapter.
- Không hứa nhà cung cấp dừng tính toán ngay khi client dừng chờ; phân biệt Stop, commit và hòa giải kết quả sau tải lại.
- Không đánh đồng quan sát học, ghi nhớ và mastery; không tuyên bố tăng hiệu quả học tập khi chưa có nghiên cứu phù hợp.
- Không gọi tích hợp thư viện hoặc tham khảo repo là phát minh thuật toán; giữ nguồn gốc và giấy phép.

## 18. Sản Phẩm Bàn Giao Và Điều Kiện Hoàn Thành

Sản phẩm bàn giao mục tiêu gồm ứng dụng web, API và các worker; hệ thống Agent/nhóm; kho học liệu; context/memory đúng scope; các workflow học tập; sơ đồ, đặc tả và tài liệu vận hành; mã/cấu hình benchmark; dữ liệu được phép phân phối cùng manifest và báo cáo kết quả theo phiên bản.

Điều kiện hoàn thành được quản lý tại `docs/IMPLEMENTATION_PLAN.md` và checklist nghiệm thu hiện có, không tạo một checklist tiến độ thứ hai trong bản mô tả này. Bốn bề mặt cần có kiểm chứng riêng cho capability đã nối; nghiên cứu cần đối sánh và nhãn độc lập theo protocol đã chốt, không chỉ một demo hoạt động.

Trong cập nhật báo cáo sau V6, Chương 3 cần bổ sung nghiệp vụ Agent riêng/nhóm và quyền; Chương 4 bổ sung kiến trúc lõi chung, actor runtime và scope; Chương 5 phản ánh FE cùng thao tác thực; Chương 6 giữ kết quả cũ có nhãn lịch sử và thêm thí nghiệm mới khi thực chạy; Chương 7 bám phần việc còn mở. Bản mô tả này không tự tái sinh hoặc sửa Word V6.

## 19. Đối Chiếu Với Bản Mô Tả Cũ

| Nội dung | Cách diễn đạt ở bản mới |
|---|---|
| Bốn vai trò nghiên cứu làm trung tâm kiến trúc | Giữ workflow nghiên cứu, bổ sung Agent độc lập và nhóm có cấu hình; không coi mọi Agent là một node DAG cố định |
| Phân biệt cách trả lời qua ba mode nguồn | Một Chat mặc định; nguồn và policy quyết định mức hỗ trợ, không dựng lại selector cũ |
| Giao diện theo tổ chức trước nâng cấp | Bốn bề mặt dùng core service chung, khác trải nghiệm và mức tự chủ |
| Bộ nhớ cá nhân và learner state | Bổ sung scope Agent/nhóm/trang, operational context và kiểm mất hiệu lực; tiếp tục tách memory khỏi mastery |
| Tăng năng lực bằng thêm vai trò | Đo lợi ích của chuyên môn hóa/cộng tác so với một Agent mạnh có cùng tools và tổng budget |
| Thực nghiệm module và P0-P3 lịch sử | Giữ nguyên, bổ sung task hội thoại/cộng tác và adapter benchmark cho runtime mới |
| Mô tả sản phẩm mục tiêu | Tách rõ hiện thực, hạn chế còn mở và claim khoa học chưa được chứng minh |

## 20. Tài Liệu Đối Chiếu

- [Mô tả cũ dùng cập nhật ELIT, mục 8](reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md).
- [Báo cáo giữa kỳ V6](reports/midterm/BAO_CAO_GIUA_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065_BIEN_TAP_V6.docx): baseline tài liệu trước đợt nâng cấp theo mốc nhóm xác nhận; số liệu lịch sử giữ nguyên.
- [Plan triển khai chính](IMPLEMENTATION_PLAN.md): revision 3.13 và CAP26/MEM26 hiện hành.
- [Ma trận trạng thái Chat](chat_modes_matrix.md) và [ma trận mục tiêu capability](agent-build-2026-11-13/UNIFIED_AI_CAPABILITIES_2026_11_16.md).
- [Context và memory theo phạm vi](agent-build-2026-11-13/SCOPED_CONTEXT_2026_11_16.md).
- [Chính sách nguồn và phản hồi tự nhiên](agent-build-2026-11-13/NATURAL_SOURCE_RESPONSES_2026_11_16.md).
- [Full flow chung](uml/06_chat_full_flow.puml) và [workflow nghiên cứu P0-P3](uml/07_agent_full_flow.puml).
- [Protocol nghiên cứu lịch sử](RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md) và [protocol quyết định học tập](research/LEARNING_DECISION_PROTOCOL.md): không tự đổi selection, nhãn hoặc kết quả đã khóa.
- [Checklist nghiệm thu](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md): giữ 644 mã cũ và phụ lục mới, chưa nghiệm thu toàn bộ.

Bản Markdown là nguồn nội dung. Bản Word đi kèm là bản xuất để đọc, trao đổi hoặc biên tập; không phải một bản báo cáo giữa kỳ mới và không tự biến mục tiêu phát triển thành kết quả đã đạt.
