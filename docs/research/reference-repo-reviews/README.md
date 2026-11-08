# Khảo sát kiến trúc các repo tham khảo

Ba báo cáo đầu khảo sát ngày **01/11/2026**, chuyển vào hồ sơ dự án ngày
**02/11/2026**. Bổ sung Xiajiao và OpenAgents ngày **02/11/2026**. Kết quả chạy
và giới hạn kiểm chứng được giữ theo từng báo cáo; các đề xuất không đồng nghĩa
đã triển khai trong TheDocAI.

**Cập nhật contract Chat 02/11:** source hiện chỉ giữ luồng kết hợp; những nhận
xét về ba mode trong hồ sơ khảo sát ngày 01/11 là snapshot trước quyết định này,
không phải yêu cầu giữ lại chúng. Kế hoạch tích hợp hiện hành phải theo
[ma trận Chat](../../chat_modes_matrix.md), không phục hồi hai mode đã gỡ.

| Repo | Báo cáo | Trọng tâm |
|---|---|---|
| DeepTutor | [Đối chiếu kiến trúc](DEEPTUTOR_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_01.md) | Capability, Agent tương tác và tiến trình học |
| Multimodal-Video-RAG | [Đối chiếu kiến trúc](MULTIMODAL_VIDEO_RAG_THEDOCAI_REVIEW_2026_11_01.md) | Transcript, frame, slide và liên kết thời gian |
| OpenKB | [Đối chiếu kiến trúc](OPENKB_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_01.md) | Wiki dẫn xuất, điều hướng tài liệu dài và vòng đời nguồn |
| Xiajiao IM | [Đối chiếu kiến trúc](XIAJIAO_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_02.md) | Chat nhóm Agent, workflow, trạng thái tool và bàn giao |
| OpenAgents | [Đối chiếu kiến trúc](OPENAGENTS_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_02.md) | Event/network, runtime connector, scoped handoff và delivery recovery |

`evidence/` lưu bản sao harness và receipt được liên kết trong báo cáo
Multimodal-Video-RAG; [đợt 02/11](evidence/2026-11-02/README.md) giữ test/probe
cho Xiajiao và OpenAgents. Những môi trường thử, log hoặc
artifact khác được nêu bằng đường dẫn Temp vẫn là tài nguyên local tạm thời,
không được chuyển toàn bộ vào repository. URL giao diện là thông tin tại thời
điểm khảo sát, không bảo đảm tiến trình vẫn chạy sau khi khởi động lại máy.

## Hướng kế thừa tổng hợp

**Thứ tự xây mới hiện hành:** [Plan triển khai revision 2.0](../../IMPLEMENTATION_PLAN.md).
Ưu tiên Agent Manager/config/membership và `@mention` có phản hồi thật trong
`fe/`, sau đó mới bus cộng tác/memory/knowledge/native/learning/Research. Mỗi
lát cắt kiểm hẹp; nghiệm thu tổng và benchmark đặt sau tích hợp. Plan này không
ghi nhận đã triển khai các capability đó hoặc cộng thêm PASS vào 644 mục cũ.

**Bản FE song song:** [triển khai workspace và ma trận chức năng](FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md)
trong `fe/`, giữ `frontend/` và deployment mặc định. Phân biệt source/control
đã giữ, test fixture và các live workflow chưa nghiệm thu.

**Thay đổi UI tiếp theo:** [báo cáo tổng hợp FE, Sổ tay DeepTutor và Studio trong Chat](FE_WORKSPACE_CHANGELOG_2026_11_02.md).
Ghi toàn bộ quyết định chuyển trang, phần source kế thừa, URL tương thích,
giới hạn backend và receipt kiểm thử của đợt mới, tách khỏi shell đầu.
Mục 11 ghi đợt port cụm UI Chat/Sổ tay DeepTutor, font/kích thước, headerless
desktop và kết quả cuối 125 browser checks; không đồng nghĩa thay backend bằng
DeepTutor hoặc nghiệm thu generation qua tài khoản thật.

**Khảo sát FE và kế hoạch trải nghiệm:** [Workspace học tập thống nhất, 02/11/2026](FRONTEND_UNIFIED_WORKSPACE_PLAN_2026_11_02.md).
Đối chiếu routing/state/stream/reader/Study/Memori của frontend hiện tại; có lộ trình
toàn dự án, tương thích URL, session boundary và ma trận regression. Toàn bộ
F0-F7 vẫn là TARGET; shell, Sổ tay và Studio đã có bản triển khai giới hạn nêu trên.

**Bản thiết kế thống nhất:** [Kiến trúc nâng cấp tích hợp năm repo, 02/11/2026](INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md).
Bản này mô tả Supervisor và trao đổi nhiệm vụ giữa Agent, knowledge navigation,
multimodal/temporal evidence, vòng học tập, bản đồ source kế thừa, lộ trình và
ma trận kiểm thử. Đây là **TARGET chưa triển khai**, không thay năm hồ sơ khảo sát
hoặc chứng nhận runtime hiện tại đã nâng cấp.

1. Giữ canonical evidence, bốn ranh giới trách nhiệm P3, Critic, personal Memori
   và atomic finalizer; mở rộng nhiều instance/capability có điều kiện, không ép
   mọi lượt chạy cùng một chuỗi cố định hoặc coi đổi framework là nghiên cứu.
2. Ưu tiên trace/handoff rõ và chờ người dùng có lưu trạng thái từ các ý tưởng
   Xiajiao/OpenAgents; dùng typed contract và quyền server-owned hiện có.
3. Bổ sung catalogue/tree có source-version lifecycle theo hướng OpenKB, rồi
   cross-modal/temporal evidence theo hướng Multimodal-Video-RAG khi admission,
   ingestion và phép đo đã sẵn sàng.
4. Học vòng tương tác/phân rã mục tiêu từ DeepTutor nhưng kiểm riêng độ đúng
   bằng chứng, độ phù hợp hành động và hiệu quả học tập.
5. Agent runtime bên ngoài chỉ là tích hợp tùy chọn qua gateway có sandbox/scope,
   không bắt buộc để thực hiện đề tài và không được vượt approval/citation gate.
