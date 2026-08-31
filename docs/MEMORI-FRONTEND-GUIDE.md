# Bộ nhớ và Sổ tay học tập - Frontend Guide

## Phạm vi hiện tại

TheDocAI dùng một trang `/memory` thay vì tách Memory và Notes thành hai sản phẩm riêng. Người dùng chuyển giữa hai loại dữ liệu ngay trong page:

- **Bộ nhớ dài hạn:** thông tin cá nhân, preference và dữ kiện giúp chatbot hiểu người dùng qua nhiều conversation.
- **Sổ tay học tập:** ghi chú, insight và kiến thức do người dùng lưu để ôn tập.

Hai loại dùng chung hạ tầng Memori nhưng khác policy. UI phải khóa loại còn lại khi người dùng đang ở một mode để tránh thêm nhầm dữ liệu.

## Thành phần frontend đang dùng

| File | Trách nhiệm |
|---|---|
| `frontend/src/routes/MemoryManagement.tsx` | Trang quản lý chính, filter, chip thống kê và modal chỉnh ghi chú |
| `frontend/src/components/memori/FactManagementPanel.tsx` | Danh sách, thêm, sửa, xóa, pin và importance |
| `frontend/src/components/memori/KnowledgeGraphView.tsx` | Đồ thị tri thức và filter graph type |
| `frontend/src/components/memori/MemorySidebar.tsx` | Tổng quan/recall nhỏ bên Chat khi được bật |
| `frontend/src/hooks/useMemori.ts` | Query/mutation và cache invalidation |
| `frontend/src/lib/api.ts` | Memori API client |

Không còn `MemoryStatsWidget` hoặc một tab Notes độc lập. Các chỉ số chính được hiển thị bằng chip gọn trong page chính.

## Data contract

Mỗi fact cần giữ tối thiểu:

- `id`, `content`, `importance`, `is_pinned`
- loại dữ liệu: long-term memory hoặc study notebook
- nguồn: manual hoặc conversation/auto-cognify
- `created_at`, `updated_at`
- metadata cần thiết để render/filter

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

1. Auto-cognify phân tích user/assistant pair.
2. Fact hợp lệ được normalize và gắn `source=conversation`.
3. Entity resolution tránh tạo entity trùng.
4. Triple validator kiểm tra quan hệ trước khi ghi graph.
5. UI refetch có thể phân biệt manual và conversation facts.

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
7. Tạo conversation mới, xác nhận auto-cognify fact có source và timestamp đúng.
