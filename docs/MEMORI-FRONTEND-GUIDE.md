# Bộ nhớ và Sổ tay học tập - Frontend Guide

## Phạm vi hiện tại

TheDocAI dùng một trang `/memory` thay vì tách Memory và Notes thành hai sản phẩm riêng. Người dùng chuyển giữa hai loại dữ liệu ngay trong page:

- **Bộ nhớ dài hạn:** thông tin cá nhân, preference và dữ kiện giúp chatbot hiểu người dùng qua nhiều conversation.
- **Sổ tay học tập:** ghi chú, insight và kiến thức do người dùng lưu để ôn tập.

Hai loại dùng chung hạ tầng Memori nhưng khác policy. UI phải khóa loại còn lại khi người dùng đang ở một mode để tránh thêm nhầm dữ liệu.

## Thành phần frontend đang dùng

| File | Trách nhiệm |
|---|---|
| `frontend/src/routes/MemoryManagement.tsx` | Trang quản lý chính, hai tab có số lượng và popover duyệt sự kiện từ chat |
| `frontend/src/components/memori/FactManagementPanel.tsx` | Danh sách, thêm, sửa, xóa, pin và importance |
| `frontend/src/components/memori/KnowledgeGraphView.tsx` | Đồ thị tri thức và filter graph type |
| `frontend/src/components/memori/MemorySidebar.tsx` | Tổng quan/recall nhỏ bên Chat khi được bật |
| `frontend/src/hooks/useMemori.ts` | Query/mutation và cache invalidation |
| `frontend/src/lib/api.ts` | Memori API client |

Không còn `MemoryStatsWidget`, tab "Tất cả" hoặc một tab Notes độc lập. Số lượng nằm ngay trong hai tab; tab đang chọn quyết định đồng thời danh sách, form thêm và graph được hiển thị.

## Data contract

Mỗi fact cần giữ tối thiểu:

- `id`, `content`, `importance`, `is_pinned`
- loại dữ liệu: long-term memory hoặc study notebook
- nguồn: manual hoặc conversation/auto-cognify
- `created_at`, `updated_at`
- metadata cần thiết để render/filter

`MemoriPendingFact` là contract riêng cho ứng viên từ hội thoại: `id`, `content`, `content_vi`, `content_en`, `source_language`, `importance_score`, `conversation_id`, `created_at`. Nó chưa phải fact hoạt động và không được trộn vào API recall. UI chọn `content_vi` hoặc `content_en` theo ngôn ngữ hiện tại và dùng `content` làm fallback cho dữ liệu cũ.

Frontend không suy ra loại fact chỉ từ màu hoặc text. Backend phải trả field phân loại ổn định.

## Luồng thêm dữ liệu

```text
User selects memory type
  -> input content and importance
  -> POST Memori API
  -> validate + insert fact in PostgreSQL
  -> commit and return fact immediately
  -> enqueue enrich_memori_facts in Celery/Redis
  -> UI optimistically prepends the returned fact; no page spinner
  -> worker creates embedding/triples and invalidates facts/stats/graph/chat-memory caches
  -> toast success or actionable enqueue/runtime error
```

Khi thêm Sổ tay học tập, backend tạo dữ liệu graph tương ứng trong worker. Một note không biến mất khỏi list khi graph enrichment thất bại; worker retry, ghi log có context và cache chỉ được invalid sau mutation/enrichment hợp lệ.

## Luồng từ hội thoại

Sau khi assistant message được lưu, ChatPipeline chỉ enqueue job và kết thúc SSE; Celery worker thực hiện:

1. Phân tích các message gần nhất và trích xuất fact bền vững về người dùng.
2. Normalize/hash nội dung, loại ứng viên trùng với fact đã duyệt hoặc ứng viên đang chờ.
3. Chỉ ghi `MemoriPendingFact`; chưa tạo active fact hoặc graph relationship.
4. UI polling nhẹ hiển thị badge và danh sách chờ duyệt theo user/workspace.
5. Người dùng chỉnh importance rồi duyệt hoặc bỏ từng item.
6. Khi duyệt, backend tạo `source_type=conversation`, giữ hai bản dịch, xóa ứng viên trong cùng transaction và enqueue embedding/triple enrichment.
7. Worker tạo triple theo từng fact và ghi `MemoriFactGraphLink`; một triple dùng chung có thể có nhiều fact làm bằng chứng.
8. Graph và thống kê mặc định chỉ trả cạnh có `MemoriFactGraphLink`, hoặc cạnh được tạo tường minh với `source_type=direct`. Các cạnh legacy không có provenance được giữ để kiểm toán nhưng không xuất hiện trong UI; dùng `include_unlinked=true` trên API graph khi cần rà dữ liệu cũ.
9. Predicate được chuẩn hóa thành canonical English key trước khi lưu; UI map key qua i18n tiếng Việt/Anh. Nếu model không trả được JSON triple hợp lệ, worker tạo một cạnh evidence-backed `related_to` (memory) hoặc `studies` (study) thay vì để graph thiếu fact.
10. Xóa/sửa fact sẽ gỡ evidence link; graph edge chỉ bị xóa khi không còn fact nào làm bằng chứng.

Failure không được silent. Backend log phải có `trace_id`/message context và health/monitoring cần phản ánh background failure.

## Quan hệ với Chat

| Chat mode | Dùng history/summary | Dùng long-term Memori | Dùng study notebook |
|---|---|---|---|
| RAG-only | Có để giải tham chiếu | Chỉ hiểu ngữ cảnh, không làm factual source độc lập | Chỉ khi nội dung có nguồn tài liệu hợp lệ theo policy |
| Hybrid | Có | Có thể tham gia context | Có thể tham gia context |
| LLM-only | Có | Không dùng graph làm factual source | Không document retrieval/citation |

Chat có công tắc bật/tắt memory recall. Tắt công tắc phải loại memory context khỏi request/runtime, không chỉ ẩn `MemorySidebar`.

## Quan hệ với Transformations

Study output có thể được lưu vào Sổ tay qua:

```http
POST /api/v1/study/outputs/notebook
```

Backend phải idempotent để một artifact/quiz/flashcard không tạo note trùng khi người dùng bấm nhiều lần. Note lưu từ transformation cần giữ `output_kind`, `output_id`, title và source document metadata.
API chỉ lưu note và trả response; embedding, graph enrichment và cache invalidation chạy trong cùng memory queue như note tạo từ trang Memory.

## Knowledge graph

UI hỗ trợ hai góc nhìn:

- Memory graph: dữ kiện thủ công và từ conversation.
- Learning graph: đối tượng/quan hệ sinh từ Sổ tay học tập.

Tên entity type và relation phải đi qua i18n mapping; không render raw enum tiếng Anh nếu có nhãn bản địa hóa. Graph API phải scope theo user/workspace để tránh lộ dữ liệu chéo.

## Cache invalidation bắt buộc

Sau create/update/delete/pin/cleanup cần invalidate tối thiểu:

- fact list theo filter hiện tại
- memory statistics
- activity chart
- knowledge graph
- chat memory preview/recall nếu đang mở

Optimistic update chỉ dùng khi có rollback. Sau mutation quan trọng, server response là nguồn chuẩn.

## UX states

Mỗi vùng phải có loading, empty, error và retry riêng. Delete cần confirm popover. Edit Sổ tay mở dialog giữa màn hình, khóa background và cho phép cập nhật nội dung thật qua API.

Theme và i18n áp dụng cho toàn page, bao gồm graph relation, tooltip, activity labels, confirm dialog và toast.

## Kiểm tra thủ công

1. Thêm long-term fact, xác nhận list/stats/graph cùng cập nhật.
2. Thêm study note, xác nhận chỉ xuất hiện ở filter Sổ tay và learning graph.
3. Sửa/xóa/pin rồi reload ở trình duyệt khác.
4. Chat Hybrid hỏi lại dữ kiện long-term; kiểm tra recall.
5. Chat RAG-only không trả factual answer chỉ từ memory nếu không có document evidence.
6. Lưu một transformation vào notebook hai lần; không tạo bản trùng.
7. Tạo conversation mới, xác nhận ứng viên xuất hiện trong popover nhưng chưa có trong long-term list/graph.
8. Chỉnh importance và duyệt, xác nhận fact có `source_type=conversation`, xuất hiện ở long-term list rồi được enrichment nền.
9. Bỏ một ứng viên, xác nhận nó không tạo fact hoặc graph relationship.
10. Đổi ngôn ngữ Việt/Anh, xác nhận sự kiện hội thoại và nhãn loại quan hệ đổi ngôn ngữ mà không gọi lại AI.
11. Xóa một fact đã enrichment, xác nhận cạnh chỉ biến mất khi không còn fact nguồn nào khác.
