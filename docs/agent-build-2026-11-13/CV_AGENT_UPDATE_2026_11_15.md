# Cập nhật hai CV — Agent và nhóm Agent

Ngày15/11/2026, Asia/Saigon. Theo yêu cầu chủ CV, cập nhật nội dung tiếng Anh
và đổi trạng thái TheDocAI thành **Completed** trong cả hai file gốc:

- [AI Engineer Intern](../research/reference/CV_AI_Engineer_Intern_Standard.docx).
- [Software Engineer Intern](../research/reference/CV_Software_Engineer_Intern_Standard.docx).

Theo yêu cầu tiếp theo, đã thay cả hai PDF cùng tên bằng bản xuất Word đã kiểm:

- [AI Engineer Intern — PDF](../research/reference/CV_AI_Engineer_Intern_Standard.pdf).
- [Software Engineer Intern — PDF](../research/reference/CV_Software_Engineer_Intern_Standard.pdf).

## Nội dung đã sửa

- Thay mô tả ba knowledge modes và mandatory four-agent workflow cũ bằng
  configurable independent agents và collaborative groups hiện hành.
- Cập nhật summary, highlight, kỹ năng liên quan và các bullet TheDocAI theo
  từng vị trí. Giữ thông tin cá nhân, học vấn và nội dung các dự án khác.
- AI CV nhấn RAG, independent model/tool loops, peer delegation, shared budget,
  ngữ cảnh nhóm, reviewed memory, Markdown skills và evidence review.
- Software CV nhấn API/revision, quản lý Agent/nhóm, phân quyền, PostgreSQL,
  transactional outbox, atomic cancellation, trace replay và per-agent actions.
- Cả hai giữ multimodal ingestion, retrieval, study activities và stack hiện có.
  Tên dự án thống nhất: `THEDOCAI (Multimodal RAG and Multi-Agent Learning Platform)`;
  dòng vai trò: `Solo Developer | Completed`.
- Dùng câu mô tả thành quả, không thêm số liệu accuracy/hiệu năng hoặc thư viện
  chưa có căn cứ. Không đưa live web, durable resume hay semantic Agent memory
  thành chức năng đã thực hiện trong CV.

Nguồn đối chiếu: [bàn giao hiện hành](../READ_FIRST_CURRENT_WORK.md),
[team context](TEAM_CONTEXT_2026_11_15.md),
[per-Agent completion](PER_AGENT_COMPLETION_2026_11_15.md),
[source policy](SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md) và
[shared TurnRuntime](SHARED_TURN_RUNTIME_2026_11_14.md).

## Kiểm tra file và bố cục

- Sửa trực tiếp text runs trong OOXML, giữ nguyên font, paragraph/list styles,
  ảnh, hyperlink, section, khổ giấy và lề của từng bản.
- Mỗi file sửa11 text runs. AI giữ49 paragraphs và17 ZIP parts khác nguyên
  byte; Software giữ51 paragraphs và15 ZIP parts khác nguyên byte.
- ZIP CRC và mọi XML/relationship parse hợp lệ. Sau khi bỏ text để so cấu trúc,
  XML trước/sau giống nhau; không có thay đổi formatting ngoài nội dung chữ.
- Không còn `In Development`, `three knowledge modes` hoặc `four-agent` trong
  hai bản. `Completed` và mô tả independent agents có trong cả DOCX lẫn PDF.
- Đã mở read-only và xuất PDF bằng Microsoft Word: AI **2 trang**, Software
  **2 trang**. Đã render/xem cả4 trang; chữ nằm trong trang, ảnh và bullet đầy
  đủ, nội dung cuối file không mất. Bản PDF đã kiểm được dùng thay PDF gốc theo
  yêu cầu tiếp theo; bản xuất kiểm và PNG vẫn được giữ ngoài Git.
- Lượt Word COM/PowerShell đầu gặp treo; kiểm cuối thành công qua Word/VBScript.
  Đã đóng các Word và PowerShell do phiên kiểm này tạo; không để tác vụ nền.

| File | SHA-256 bản đã cập nhật |
|---|---|
| AI Engineer | `77f2a635f5d88f8458a1ee067ffef6b949ff5649fb8274e952a063e7d46c919b` |
| Software Engineer | `ee3a4d3e92476de401ce884bc4123ad717f58d8bd9c6dd9185d9436db1f25394` |

## Thay hai PDF theo yêu cầu tiếp theo

Đối chiếu SHA-256 của cả hai DOCX trước khi dùng lại bản xuất Word: khớp đúng
hai hash ở trên. Backup cả hai PDF cũ trước khi thay; PDF mới giống nguyên byte
với bản Word/PDF đã render và xem4 trang. Kiểm lại sau thay: mỗi file2 trang,
có `Completed`, mô tả independent agents/nhóm, không còn các câu cũ.
Không cần mở lại hoặc can thiệp vào cửa sổ Word chủ CV đang dùng.

| PDF mới | Bytes | SHA-256 |
|---|---:|---|
| AI Engineer |85843| `cda0aea762be0859c7c399814ec4d2e1b917685742e979b99c3e1a2364b3b9c3` |
| Software Engineer |131423| `802714d936a20a5f59bd18d0fe54de962d0b8867e9284a285071c8469aa744c0` |

PDF cũ giữ trong `original-pdfs/` bên dưới folder backup; receipt
`verification/published-pdf-check.json` có hash trước/sau và DOCX nguồn.

## Bảo toàn và bàn giao

Bản gốc, JSON đối chiếu từng đoạn, PDF và ảnh kiểm tra nằm tại:
`D:/DUANCNTT/TheDocAI-backups/2026-11-15/cv-agent-update-v1/`.
Chỉ cập nhật bốn file CV có sẵn theo yêu cầu; backup, ảnh kiểm tra và tools
render nằm ngoài repository.

| Bản gốc | SHA-256 |
|---|---|
| AI Engineer | `bb769f863928a891586d08fc94d8f57cd3951d77265cc8d83b6abc68255c966b` |
| Software Engineer | `4967d2f0265057dbcd5ed00b7ea5f5a34aed3429a784a42e19d87d7707aabb74` |

Phiên này chỉ sửa hai CV (DOCX và PDF) và tài liệu bàn giao tương ứng; không sửa source,
runtime, cấu hình hay deployment. Không cần chạy lại test FE/BE cho thay đổi CV.
Không commit/push. Việc cập nhật CV đã hoàn tất; công việc kỹ thuật tiếp theo
vẫn theo mục6 trong bàn giao hiện hành và canonical implementation plan.
