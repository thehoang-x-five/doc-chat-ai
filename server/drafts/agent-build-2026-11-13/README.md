# Bảo toàn bản nháp từ phiên trước

Bảy file chưa được Git theo dõi đã tồn tại khi tiếp nhận HEAD `2cb4aad`.
Chúng được di chuyển nguyên nội dung vào đây, không xóa hoặc đưa vào runtime.
`add_notebook_threads.py` trước nằm trong `alembic/versions/`, tham chiếu parent
`agent_memory_v1` không tồn tại; để nguyên sẽ phá Alembic dù chưa có Notebook API.
Sáu file còn lại giữ đường dẫn tương đối từ `server/`.

Memory hiện hành nằm trong `app/db/models.py`, `schemas/agents.py` và
`services/agentic/memory_repository.py`; không import bản memory cũ tại đây.
Notebook models/schema trong đây chưa đăng ký, chưa có executor/API/acceptance.
Script archive hiện hành là `scripts/archive_agent_reference_repos.mjs` ở root.
Không chạy migration hay tích hợp các bản nháp chỉ vì chúng có mặt trong repo.
