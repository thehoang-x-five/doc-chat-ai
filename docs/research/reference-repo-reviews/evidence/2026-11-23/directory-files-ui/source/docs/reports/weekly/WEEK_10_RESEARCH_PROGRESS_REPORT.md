# TUẦN 10 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.  
**Cập nhật:** 23/11/2026. Bổ sung tiến độ sau bản tuần 10 ngày 31/10; không quy các công việc tháng 11 về tuần 25–31/10.

## 1. Công việc đã thực hiện

- Cập nhật mô tả đề tài theo góp ý giảng viên; làm rõ sản phẩm, đóng góp nghiên cứu và phạm vi chưa hoàn tất.
- Hợp nhất Chat thành một trải nghiệm mặc định, bỏ ba mode nguồn; đồng bộ giao diện trả lời, citation và thao tác của Chat, Agent riêng và nhóm Agent.
- Phát triển Agent có chỉ dẫn, skills, công cụ và bộ nhớ riêng; nhóm có trưởng nhóm, giao việc cho Agent thực thi thật, phản hồi và tệp theo từng lượt chạy. Dùng chung lõi gọi model, ngữ cảnh và kiểm chứng nhưng không chia sẻ quyền hoặc bộ nhớ riêng mặc định.
- Bổ sung lịch sử gần, truy hồi trao đổi cũ và tóm tắt có kiểm tra nguồn gốc; đưa đóng góp công khai vào ngữ cảnh từng thành viên để hỗ trợ tiếp nối công việc. Mức giảm lặp còn cần kiểm chứng.
- Xử lý nguồn yếu: giữ dữ kiện đã xác minh, cho phép giải thích hoặc hướng dẫn bổ sung tự nhiên nhưng không đoán dữ kiện riêng hay tạo citation giả. Sửa truy hồi nhầm hàng đầu của chunk thành hàng đầu CSV; cập nhật plan, sơ đồ và tiêu chí kiểm thử.
- 20/11 bổ sung chuẩn trả lời chung và trần quyền công cụ; Sổ tay chọn học liệu, dùng retriever/kiểm chứng chung và lưu citation theo trang, không tự nhận quyền hoặc memory của Chat.
- Giữ32.000 input theo lựa chọn người dùng; bổ sung bàn giao kết quả công khai qua lượt user mới, không tự nâng trần/chạy nền. Tách trạng thái hết budget, lỗi kiểm chứng và lỗi truy xuất; chưa nghiệm thu hoàn thành nhiệm vụ nhóm dài.
- Lượt tiếp20/11 giữ USER goal gốc qua handoff, giới hạn evidence cho actor/Critic và bỏ truy xuất thừa sau hỗ trợ đã duyệt. Sổ tay thêm gợi nhớ lượt cũ theo trang bằng selector chung; không nhận đã có đầy đủ Memori/rolling summary.
- 21/11 đối chiếu tool composition của DeepTutor, nối5 tool đọc nguồn/tệp vào actor theo grant: nguồn đúng phiên bản/chunk, public draft list/read/search. Có hash recheck theo root, không mở filesystem/web/exec hoặc tự cấp thêm quyền cho Agent cũ. Chưa đo cải thiện chất lượng model sau thay đổi này.
- Nối Vision, Study native, tạo ảnh tường minh và đề xuất nhớ chờ duyệt cho Agent/nhóm. Study chỉ enqueue sau lưu đáp án/Edit thành công; ảnh có receipt chống gọi trùng, không chuyển private memory vào provider. Sửa FE chặn nhầm media và giữ ảnh khi Edit; không tự tăng grant hoặc ngân sách.
- Hoàn thiện memory Agent/nhóm: phiên bản/khôi phục, hợp nhất có duyệt và hoàn tác, persistent vector local theo scope; xóa purge cả snapshot/originals ẩn. Nhóm liên kết public request/result và có bounded sửa lặp. Sổ tay thêm rolling extractive summary theo trang và Vision upload/citation/history/reset; không trộn memory cá nhân hoặc gửi lại raw ảnh ngầm.
- Gọn lại trang Agent: mở tiếp hội thoại, cấu hình/bộ nhớ/lịch sử chung một panel phải với icon trên header, menu chọn công cụ/tài nguyên gọn. Sửa Stop trước root và khi lượt vừa hoàn tất; thay đổi UI này không phải thực nghiệm cải thiện AI.
- 22/11 đồng bộ drawer Agent với Chat, đẩy cả header; cấu hình liền trang, bỏ tab phụ/subtitle và trạng thái tải dở. Memory thêm gợi nhớ theo hội thoại bằng selector chung, đúng scope; preview không phải bằng chứng model đã dùng, không tự cấp quyền hay sửa ký ức.
- Kiểm Chat tạo Word thật: sửa partial review làm mất bảng và chặn đóng gói câu lỗi AI thành file; một lần soạn lại được kiểm chứng độc lập, cùng nguồn/model/budget. Mẫu Agent giữ16 quyền, Office bật chủ động; không thay cấu hình cũ.
- Hợp nhất kho tệp ở header Chat/Agent/nhóm/Sổ tay, lọc ảnh và7 định dạng; chặn cả tệp lỗi lịch sử. Gọn hồ sơ nhóm và form tạo Agent/nhóm liền trang; không đổi quyền, model hoặc32k.
- 23/11 sửa đường vào/tạo Agent, gộp hồ sơ nhóm, thêm xuất xứ/preview và lọc tệp theo cuộc nhóm. Thu gọn cấu hình, đồng bộ menu Chat/Agent/nhóm với xóa hội thoại có xác nhận; không xóa dữ liệu thật để thử UI.

## 2. Kiểm thử sản phẩm

22/11 bổ sung tạo/xuất MD/TXT/CSV/DOCX/XLSX/PDF/PPTX dùng chung Chat,
Agent/nhóm và Sổ tay; renderer xác định thay vì chạy mã model, quyền actor
riêng và download kiểm lại nguồn/branch/reset. Đây là tiến độ sản phẩm;
không dùng kết quả mở file/API/UI để kết luận hiệu quả học tập hoặc Agent
thông minh hơn. [Báo cáo và receipt](../../agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md).

Kiểm trên workspace `huhuhu` với 10 học liệu hiện có; dùng cùng model `gemini-3.1-flash-lite`, giữ kết quả lỗi và không thay rubric sau khi xem đáp án.

| Phạm vi | Kết quả đã ghi nhận |
|---|---|
| Nguồn đủ, CSV và thiếu một phần | Baseline 16/11 đạt 10/24 ca. Sau sửa, 9 ca chọn trước trên Chat/Agent/nhóm đạt 9/9; cùng 9 ca ở baseline đạt 4/9. Chưa chạy lại toàn bộ 24 ca |
| Cộng tác nhóm | Lượt API cuối 19/11 đạt 1/3 ca; hai ca còn lỗi provider và lặp dữ kiện. Lượt trước còn lỗi vượt ngân sách. Đã có ca hai thành viên tiếp nối đúng ở lượt phát triển 17/11, nhưng chưa ổn định; chưa đạt ngang Chat |
| Hồi quy và giao diện | Bản cuối có chặn ngân sách sửa citation: 157/157 kiểm teamwork/source đạt; bộ scope/memory 93/93 đạt trước chặn cuối. Browser một hội thoại đã lưu đạt 14/14 tại desktop/mobile; không gửi model mới. Đây không phải điểm chất lượng model |
| Chuẩn chất lượng chung20/11 | Hồi quy rộng806 đạt; structured carry61, provenance/source cuối135 đạt. Sổ tay79, safety67, FE167 đạt theo suite riêng; typecheck/lint/build đạt. Browser Sổ tay44 dùng doubles, serving28 đọc kết quả thật, smoke15 đạt. Không cộng các suite thành điểm chất lượng AI |
| Model thật bốn bề mặt20/11 | V8 đạt12/12: đủ nguồn, partial, general không chọn tài liệu ×4 surface, cùng model3.1. Giữ các lượt lỗi trước; đây là functional smoke, chưa phải parity dài lượt/equal-budget |
| Nhóm nhiều bước20/11 | V6 basic12/12 nhưng team1/3; v11 team0/3, v12/v13 continuation đều0/1. V13 provider503/429 ngay generation đầu, không có đáp án mới; dừng gửi thêm, không đổi model. Giữ fail và chưa nhận nhiệm vụ dài hoàn tất |
| Context và budget bổ sung20/11 | Broad source cuối815/815, core83/83; Sổ tay82/82:200 lượt/reset/khác trang/revoke/đọc đồng thời. Smoke cuối15/15. Giữ các receipt lỗi trước khi sửa; không chuyển các số này thành điểm chất lượng AI |
| Tool Agent21/11 | Broad842 đạt trước chuẩn hóa numeric cuối, focused source cuối89 và Sổ tay82 đạt; catalog serving5/smoke15 đạt. Kiểm source/file/branch, quyền và race; không tạo AI turn mới hoặc sửa cấu hình Agent cũ. Chưa benchmark model chọn tool/cộng tác tốt hơn |
| Vision21/11 | Source Vision cuối869 hồi quy, focused76 và Sổ tay82 đạt. Live cùng model: Agent riêng đọc đúng mã/màu và citation ảnh; nhóm lỗi quota tại Critic, tổng1/2, không retry/đổi model. Dữ liệu cũ giữ nguyên; không tính lỗi quota thành pass |
| Hành động actor21/11 | Source cuối908/908 broad,44/44 tập trung/HTTP với DB thật/provider doubles; Sổ tay82/82, FE169/169, typecheck/lint/build đạt. Đã nạp5173; smoke15/browser24 đạt sau sửa checker citation, giữ lỗi trước. Study/image/memory live và parity còn gate; không cộng suite thành điểm AI |
| Memory/Sổ tay tiếp21/11 | Agent/Chat922/922, Sổ tay93/93 gồm420 lượt và migration roundtrip; FE170/170, browser memory34 và Sổ tay50 với doubles. Migration serving bảo toàn10 học liệu/cấu hình cũ, smoke sau ready15/15. API/UI serving và các lỗi checker ghi riêng trong báo cáo hoàn thiện; không đo lại hiệu quả model |
| UI Agent/Stop tiếp21/11 | Browser29/29, memory34/34 trước đổi icon cuối; FE170/typecheck/lint/build và smoke15 đạt. Bundle5173 đã cập nhật. Baseline parity cũ lỗi AIConfig không thuộc scope, giữ fail; không đo chất lượng model hoặc chạy lại644 |
| Panel/gợi nhớ22/11 | BE32 và31 theo suite; FE170, UI40, memory34 đạt; Chat panels42 trước guard cuối chỉ thuộc Agent. Serving huhuhu27 và smoke15 đạt, không AI turn mới. Preview đúng scope khác receipt đã nạp; giữ fail fixture/early health, không thay số thực nghiệm nghiên cứu |
| Chat tạo file22/11 |7 POST thật trong huhuhu: hỏi nguồn/nối tiếp đã có câu đúng, nhưng Word mất cấu trúc và lượt sau gặp quota503/429. Sau sửa307 hồi quy, Sổ tay94/2 migration skip, serving8/smoke15 đạt. Chưa có full Word model pass sau bản cuối; giữ fail, không retry/đổi model. [Chi tiết](../../agent-build-2026-11-13/CHAT_FILE_LIVE_2026_11_22.md) |
| Kho tệp/UI nhóm, chốt23/11 |189 hồi quy,172 FE unit, browser36/Sổ tay52 và serving22/smoke15 đạt. Đây là kiểm kỹ thuật, không lượt model mới hoặc thực nghiệm AI; quota/Word acceptance còn mở. [Chi tiết](../../agent-build-2026-11-13/FILE_LIBRARY_UI_2026_11_22.md) |
| Danh mục/xuất xứ tệp23/11 |191 hồi quy,172 FE unit; browser48 danh mục/54 tệp/29 menu/35 memory, Sổ tay52; serving huhuhu49/smoke15 đạt. Danh sách gọn có lề, cấu hình nhóm mở trong Chat, thanh lưu chỉ đúng tab. Giữ nguồn gốc và quyền preview/download; chưa thay kết quả nghiên cứu hoặc đóng quota/Word acceptance. [Chi tiết](../../agent-build-2026-11-13/AGENT_DIRECTORY_FILES_UI_2026_11_23.md) |

## 3. Nghiên cứu và thực nghiệm

Hướng nghiên cứu giữ ba trục: truy hồi bằng chứng đa phương thức, kiểm chứng câu trả lời và hỗ trợ quyết định học tập. Agent riêng/nhóm mở rộng bài toán phối hợp nhiều bước và ngữ cảnh nhiều lượt; đóng góp cần đánh giá là **cơ chế phối hợp và kiểm chứng có kiểm soát**, không phải số lượng Agent hay thay đổi giao diện.

Các phép đo đã có từ **23/10**, chưa đo lại trên kiến trúc Agent mới:

| Phép đo | Kết quả và giới hạn |
|---|---|
| MultiModalQA, 140 câu dev | Recall@5: vector/kết hợp văn bản 68,89%; thêm ảnh/bảng 65,17%. Chưa cải thiện chung; đây là truy hồi trong tập ứng viên, không phải QA đầu cuối |
| RAGTruth, 30 response test | Precision 35,71%; Recall 83,33%; F1 50,00%. Còn báo nhầm; đánh giá mức response, không phải span-level |
| Cognitive Tutor, 3.200 tương tác test | Brier: cách cũ 0,2763; Beta 0,2328; logistic 0,2152. Beta cải thiện so với cũ nhưng chưa tốt bằng logistic; chưa chứng minh learning gain |

## 4. Hạn chế và bước tiếp theo

Tiếp tục kiểm mất dữ kiện, lặp và hoàn thành nhiệm vụ nhóm trong32k/lượt. Các chức năng memory lifecycle và Sổ tay summary/Vision đã nối, nhưng acceptance model thật dài lượt,16 Study outputs/tạo ảnh, export đa định dạng và nghiên cứu đối sánh vẫn mở. Video chưa được xác nhận hoàn tất sau sửa. Chưa có đánh giá chuyên gia hoặc bằng chứng người học tiến bộ hơn.

Thực nghiệm tiếp theo đối sánh Chat, Agent riêng và nhóm trên cùng model, nguồn, quyền và tổng ngân sách; tách tác động của kiểm chứng, phối hợp và bộ nhớ. Khóa tập kiểm/rubric trước chạy, đo tính đúng, đầy đủ, citation, hoàn thành nhiệm vụ, token và độ trễ; không dùng hồi quy kỹ thuật thay kết luận khoa học.

**Minh chứng:** [Kết quả nghiên cứu 23/10](../submission/SUBMISSION_STATUS_2026_10_23.md), [kiểm thử huhuhu](../../agent-build-2026-11-13/HUHUHU_FIXES_2026_11_17.md), [cộng tác Agent](../../agent-build-2026-11-13/TEAM_CONTINUATION_2026_11_17.md), [plan hiện hành](../../IMPLEMENTATION_PLAN.md).

[Memory và Sổ tay21/11](../../agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md) tách chức năng đã nối khỏi nghiệm thu model và giữ nguyên số nghiên cứu23/10.

[Nâng hành động21/11](../../agent-build-2026-11-13/AGENT_ACTIONS_2026_11_21.md) ghi rõ source/test/serving, quota và các tiêu chí chưa đạt; không thay số nghiên cứu23/10.

[Triển khai và kiểm thử20/11](../../agent-build-2026-11-13/UNIFIED_QUALITY_2026_11_20.md)
ghi riêng source cuối, lượt model bổ sung và các gate chưa nghiệm thu.
