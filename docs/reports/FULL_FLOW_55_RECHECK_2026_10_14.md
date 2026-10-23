# Kiểm thử lại ngày 14/10/2026

Workspace: `huhuhu` (`322ee8a9-ddc2-445d-9f71-af0b9f91829b`). Dùng lại 10 tài liệu đã Enriched, 417 chunks; không upload mới trong lượt này. Đối chiếu với `FULL_FLOW_55_TEST_MATRIX_2026_10_05.md`.

## Kết quả chính

| Nhóm | Kết quả mới | Bằng chứng và giới hạn |
|---|---|---|
| Chat API E2E | **9/12 đạt** | Đã sinh được nội dung/citation; các ca sinh nội dung ghi provider CloudCode. Ba ca chưa đạt được phân tích dưới đây. |
| Study | **12/16 DONE + reload** | Bốn ca không qua quality contract. Cả 12 ca DONE còn semantic `warning`; chưa có đánh giá nội dung độc lập. |
| API probe | **9/9 đạt** | Owner và chưa đăng nhập; không chạy 6 foreign-account checks vì không có phiên đăng nhập còn hạn của tài khoản ngoài workspace. |
| Quiz/Flashcard | **4/4 checks đạt** | Tải Quiz/Flashcard, nộp Quiz và review Flashcard chống gửi trùng; DB có một observation `quiz` và một `flashcard`. Probe tổng là **4/5**, vì AgentRun được chọn không có approval. |
| Podcast MP3 | **Không đạt** | POST export nhận 202, worker retry rồi `failed`; Edge TTS WebSocket trả HTTP 403. Không có file MP3 tải về. |
| Backend regression | **931/931 đạt** | Môi trường test tạm `/tmp/full55-tests-20261014`, dùng runtime dependencies và `requirements-test.txt`; JUnit lưu bên dưới. Test approval 422 cũ không tái hiện trong lượt này. |
| Frontend/schema | Đạt | ESLint, production build (3981 modules), `alembic check` không có schema drift. Docker services healthy khi bắt đầu lượt chạy. |

Image runtime không chứa pytest; host venv thiếu `redis` khi collection. Sau hai lần thử môi trường chưa đủ, suite đầy đủ được chạy thành công trong venv test tạm của backend container. Không thay đổi source hoặc requirements để đạt số liệu này.

## Các ca chưa đạt

**Chat:**

- `linked_04_summary_followup`: chỉ trượt `actionable_steps`. Câu trả lời có đủ tiêu đề `Bước 1…4` và nội dung tải dữ liệu, chia tập, huấn luyện, đánh giá; runner chỉ nhận dòng bắt đầu bằng `1.`/`1)`. Đây là lỗi nhận dạng định dạng của phép chấm, không phải bằng chứng thiếu bốn bước. Giữ nguyên cờ fail trong artifact.
- `independent_07_pdf_formula`: có công thức và 12 citation, nhưng validation fail, faithfulness proxy 0.13; alignment ghi 11 numeric mismatches. Cần đối chiếu các ký hiệu/toán và cách đọc citation `[Source N]` với nguồn trước khi kết luận đúng hoặc sai. Chưa sửa hay bỏ gate để chuyển thành pass.
- `independent_12_rag_only_p3`: chỉ trượt từ khóa `gradient`; câu trả lời dùng `GD`, trả phần có thể xác minh và nêu chưa đủ bằng chứng cho liên hệ GD/scaling. Critic ghi `verification_action=refuse`, 7/10 claims supported. Cần đối chiếu gold answer và phép chấm thuật ngữ; không tự nâng thành pass.

P95 của 12 lượt Chat tuần tự là **104.2 giây**. Đây là sample nhỏ có ca fail, chưa phải phép đo tải/SLO.

**Study:**

| Tác vụ | Validation cuối sau correction |
|---|---|
| `annotated_reading` | Thiếu mục bắt buộc `trich`. |
| `canvas_board` | Không đủ ít nhất hai cột có nội dung. |
| `case_study` | `Source grounding is critically low`. |
| `five_min_lesson` | Ngôn ngữ narration/visible text không đạt `vi` ở các cảnh 2, 3, 5, 6, 7. |

Video dừng ở validation kịch bản; chưa tạo bộ ảnh và chưa xuất MP4. Podcast có kịch bản DONE nhưng export MP3 fail; hai kết quả này được ghi riêng.

## Đối chiếu 55 tiêu chí

`AUTO` nghĩa là có regression trong suite mới; `MỘT PHẦN` chỉ có nhánh live được nêu; `FAIL` là gate trượt trong lượt này; `CHƯA` nghĩa là không có phép thử live mới. Không cộng các trạng thái này thành 55/55 đạt.

| # | Tiêu chí | 14/10 | Phạm vi kiểm lại |
|---:|---|---|---|
| 1 | Auth/session | AUTO | Runner dùng phiên đăng nhập hiện có; chưa đi qua form đầy đủ. |
| 2 | OAuth callback | AUTO | Chưa IdP/restart live. |
| 3 | Workspace CRUD/role | MỘT PHẦN | Đọc workspace cũ; chưa CRUD/role live mới. |
| 4 | Thu hồi quyền/IDOR | MỘT PHẦN | Unauthenticated 401; foreign live chưa chạy. |
| 5 | API key encryption/rotation | AUTO | Chưa rotation production. |
| 6 | Model catalog/Auto/quota | MỘT PHẦN | Catalog 200, CloudCode Auto sinh được; chưa live Cloudflare fallback. |
| 7 | Credential scope/process | AUTO | Chưa fault injection đa process. |
| 8 | Upload type/size/magic | AUTO | Không upload mới. |
| 9 | Video/malware policy | AUTO | Chưa malware scanner production live. |
| 10 | Duplicate upload/cleanup | AUTO | Chưa request upload đồng thời live. |
| 11 | Extract đa định dạng | CHƯA | Dùng lại 10 tài liệu; chưa audio/URL mới. |
| 12 | Clean/structure/chunk | MỘT PHẦN | 417 chunks tồn tại; chưa đối chiếu extraction gold set. |
| 13 | Embedding/index/graph | MỘT PHẦN | Retrieval dùng tài liệu đã Enriched; chưa ingest mới/gold recall. |
| 14 | Ingestion reconcile/failure | AUTO | Chưa kill worker live. |
| 15 | Reindex/version race | AUTO | Chưa concurrent reindex live. |
| 16 | Retrieval đa phương thức | MỘT PHẦN | CSV, DOCX, native-image cases đạt; PDF quality gate trượt. |
| 17 | Selected-document scope | MỘT PHẦN | Chat/Study theo ID chọn; chưa tất cả tổ hợp ACL. |
| 18 | RRF/dedup/rerank/top-k | AUTO | Chưa locked recall@k benchmark. |
| 19 | No-source/fallback | MỘT PHẦN | No-source refusal đạt; chưa fault test fallback. |
| 20 | Claim/citation/reload | MỘT PHẦN | Có citation; PDF quality gate trượt, chưa expert adjudication. |
| 21 | Intent/tool/negation | MỘT PHẦN | Metadata tool đạt; greeting/negation chưa live đủ. |
| 22 | Follow-up/mode context | MỘT PHẦN | Context follow-up đạt; checklist trượt bộ nhận dạng bước. |
| 23 | RAG-only boundary | MỘT PHẦN | No-source refusal đạt; P3 trả giới hạn nhưng trượt từ khóa. |
| 24 | Hybrid Standard RAG | MỘT PHẦN | Sinh câu trả lời trở lại; PDF validation vẫn trượt. |
| 25 | LLM-only isolation | MỘT PHẦN | Một ca đạt, không citation; isolation regression đạt. |
| 26 | Input image/generation | MỘT PHẦN | Native-image comparison đạt; chưa attached-image generation. |
| 27 | Document/Study routing | MỘT PHẦN | Metadata và tạo 16 Study jobs; 4 output contract fail. |
| 28 | Multi-tool partial failure | AUTO | Chưa live batch lỗi có chủ đích. |
| 29 | Guardrail/PII/injection | AUTO | Chưa red-team live. |
| 30 | SSE timeout/cancel/duplicate | AUTO | Chưa disconnect live giữa token. |
| 31 | Edit CAS/rollback | AUTO | Chưa process crash live. |
| 32 | Save/reload/cache/delete | MỘT PHẦN | Persistence audit; chưa delete/cache race live. |
| 33 | Complexity router | MỘT PHẦN | Có AgentRun completed; chưa toàn bộ routing matrix live. |
| 34 | P0-P3 variants | AUTO | Chỉ P3 live; chưa live đủ bốn variant. |
| 35 | Typed DAG scheduler | AUTO | Chưa fault injection từng step live. |
| 36 | Evidence/conflict/provenance | MỘT PHẦN | P3 comparison/native-image đạt; chưa conflict gold set. |
| 37 | Learner profile thiếu/timeout | AUTO | Chưa diagnostic decision live mới. |
| 38 | Critic/table citation gate | MỘT PHẦN | P3 bounded verification hoạt động; chưa expert review. |
| 39 | Budget/token/usage | AUTO | Chưa đối soát provider bill. |
| 40 | Recovery/lease/idempotency | AUTO | Chưa kill worker live. |
| 41 | Approval/reject/revoke | AUTO | Regression đạt; AgentRun probe không có approval. |
| 42 | Short/long/graph memory | AUTO | Chưa full memory recall live mới. |
| 43 | Pending fact approve/reject | AUTO | Chưa mutation candidate live mới. |
| 44 | Memory scope/invalidation | AUTO | Owner read 200; foreign live chưa chạy. |
| 45 | Đủ 16 Study types | FAIL | 12/16 DONE + reload; 4 quality-contract ERROR. |
| 46 | Study source/model/no-content | MỘT PHẦN | Hai nguồn Iris và Auto; chưa đầy đủ biến thể. |
| 47 | Study queue/poll/retry/cancel | MỘT PHẦN | Poll DONE/ERROR; correction đã chạy; chưa cancel/user retry live. |
| 48 | Quiz/Flashcard observation | MỘT PHẦN | Hai observations, duplicate keys đạt; chưa mastery dài hạn. |
| 49 | Audio/video/export | FAIL | Podcast MP3 fail HTTP 403 TTS; video chưa vượt script validation. |
| 50 | UI paging/responsive | CHƯA | Lint/build đạt; chưa browser interaction/screenshot. |
| 51 | Analytics/feedback/notification | MỘT PHẦN | Analytics owner 200; chưa các nhánh còn lại live. |
| 52 | Migration/restart/degraded | MỘT PHẦN | Schema check sạch, Docker healthy; chưa production rollback/fault. |
| 53 | IDOR/SSRF/token/rate limit | AUTO | Security regression đạt; foreign probe live chưa chạy. |
| 54 | Locked benchmark/expert/baseline | CHƯA | Chưa đối sánh test split/expert mới. |
| 55 | Soak/load/provider fault/SLO | CHƯA | 12 turn tuần tự không phải soak/load; latency còn cao. |

## Kết luận và artifact

**Chưa đạt gate phát hành product.** Core Chat đã hoạt động trở lại; regression đạt 931/931, nhưng Study còn bốn output-contract errors và media export chưa hoạt động. Ưu tiên tiếp theo: kiểm tra phép chấm checklist/GD/toán, xử lý bốn Study contracts và Edge TTS 403, sau đó rerun các ca tương ứng. Các mục browser, foreign ACL, production/fault/load và benchmark vẫn cần bằng chứng riêng.

- Chat: `server/evaluation/results/internet_course_e2e/20261014_huhuhu_chat_rerun/summary.json`.
- Study: `server/evaluation/results/full_flow_55/20261014_huhuhu_study_16.json`.
- API probe: `server/evaluation/results/full_flow_55/20261014_huhuhu_api_probe.json` (runner được gọi với foreign selector trả `None`, sau khi DB xác nhận không có foreign user có session hợp lệ).
- Learning probe: `server/evaluation/results/full_flow_55/20261014_huhuhu_learning_probe.json`.
- MP3 export: `server/evaluation/results/full_flow_55/20261014_huhuhu_audio_export.json`.
- Backend JUnit: `server/evaluation/results/full_flow_55/20261014_huhuhu_backend_tests.xml`.

Không sửa source hoặc bộ chấm trong lượt recheck. Workspace và các job được giữ lại để xem trên UI.
