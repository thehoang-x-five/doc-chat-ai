# Kiểm tra nghiệm thu sản phẩm ngày 20/10/2026

## Phạm vi

Kiểm tra sản phẩm local Docker, tách khỏi benchmark nghiên cứu. Không xóa job lỗi,
không đổi trạng thái để làm đẹp kết quả, không cộng các lần chạy thành 55/55.
Workspace `huhuhu` đã dọn trước đó không bị sửa. Dữ liệu mới nằm ở:

- `product-acceptance-20261020-fresh`: `6299073c-05cd-458c-9baf-941edf4cabbf`.
- Study dùng workspace regression: `f5234304-a9f0-4632-8813-eca5d6d81b1a`.
- Probe tài khoản tạo user/workspace riêng; chỉ dọn artifact/workspace do probe tạo.

Evidence bên dưới ở `server/evaluation/results/full_flow_55/`, giữ cục bộ.

## Kết quả đã có

| Phép kiểm | Kết quả và giới hạn | Evidence |
| --- | --- | --- |
| Upload mới | 10/10 file `READY_ENRICHED`; 30 job OCR/Index/Enrichment DONE; 417 chunk, 13 asset và 13 native embedding. Không có audio trong bộ 10 file | `20261020_product_fresh_upload_chat/summary.json` |
| Chat trước sửa | Workspace regression đạt 12/12; lượt upload mới chỉ 10/12. Lỗi checklist nối tiếp mất ngữ cảnh và proxy số học không nhận tổng `50+50+50`. Giữ nguyên kết quả thất bại | `20261020_product_chat12.json`, `20261020_product_fresh_upload_chat/summary.json` |
| Chat sau sửa | **12/12 ca đạt**, trên chính workspace vừa upload ở trên; không upload lại. Runner tổng vẫn `passed=false` vì cố ý chỉ đánh dấu fresh-upload pass khi không dùng `--workspace-id`; 12 `chat_results` đều pass. Latency cao nhất 109,126 giây, không phải SLO đạt | `20261020_product_chat12_postfix/summary.json` |
| Tài khoản/browser | Đăng ký hai tài khoản; owner/viewer/editor, thu hồi thành viên và logout vô hiệu phiên. 16 màn desktop/mobile; mở học ngay, công thức/bảng, tải file thực, hủy/xác nhận xóa, theme/ngôn ngữ đều đạt | `20261020_product_account_browser_download_controls/probe.json` |
| UI Study | 30/30 màn cho 15 dạng kết quả hoàn thành: modal vừa viewport, có nội dung, bảng/diagram, Escape; không JS exception/HTTP error. Read-only, session setup nội bộ và catalog fixture; không chứng minh chất lượng factual hay playback | `20261020_product_study_views/probe.json` |
| UI media mới | Thêm 4/4 màn podcast/video mới trên desktop/mobile, không tràn hoặc lỗi runtime. Không kiểm playback bằng probe read-only này | `20261020_product_media_views_v10/probe.json` |
| Study 16 loại | Một lượt đầy đủ 15/16 DONE + reload, podcast ERROR. Instruction chung của lượt này không phải toàn bộ prompt mặc định UI | `20261020_product_study16.json` |
| Podcast sửa lại | Job mới dùng prompt UI hoàn thành; MP3 export/download/decode và âm lượng đạt. **149,064 giây**, chưa đúng yêu cầu prompt 5-7 phút; gate media hiện chỉ kiểm duration dương. Có hai lượt podcast lỗi trước sửa, không xóa. Source fingerprint đổi trong lúc sửa Chat; không coi là đóng băng toàn repo | `20261020_product_podcast_v10.json`, `20261020_product_podcast_v10_export/evidence.json` |
| Podcast v11 và pacing | Job mới DONE, 24 lượt thoại/1174 tiếng; audio trước pacing **269,568 giây**. Bản copy kiểm export mới qua API/Celery đạt **299,976 giây**, decode/audible và gate đúng khoảng 300-420 giây với sai số codec 0,1 giây. Copy kịch bản không phải lượt generation mới; bản gốc không bị sửa | `20261020_product_podcast_v11.json`, `20261020_paced_podcast_duration_verified/evidence.json`, `20261020_media_pacing_recheck/manifest.json` |
| MP4 trước sửa | 15 ảnh khác nhau, H.264/AAC 1280×720, giải mã được và có tiếng; **218,548 giây**, không đạt gate 240-360 giây. Frame còn lớp chữ che hình, đã sửa code nhưng chưa dùng kết quả cũ để xác nhận bản mới | `20261020_product_video_export/evidence.json` |
| MP4 mới | 15 ảnh, đủ hình/tiếng/giải mã, không còn lớp chữ phủ; **239,547 giây**, vẫn dưới gate 240 giây. Xem frame thật phát hiện **chữ/công thức méo trong chính ảnh AI** dù prompt đã cấm text. Không đạt nghiệm thu chất lượng video; file hợp lệ không có nghĩa minh họa đúng | `20261020_product_video_v10_export/evidence.json`, `frame-1.jpg` |
| Upload âm tính | PDF/PNG giả, executable, archive nén và video đầu vào nhận 415; private URL nhận 201 vì API tạo job bất đồng bộ, sau đó worker chặn và job ERROR. Đã xác minh lại qua API và DB; các assertion lỗi encoding/kỳ vọng reject đồng bộ giữ riêng | `20261020_product_upload_security.json`, `20261020_product_url_denial_verified.json` |
| Regression liên quan | 113 test Study/quality; 60 test Chat/mode/numeric; 27 test video; 36 test frontend math/model/provider đều đạt. Đây là các nhóm có giao nhau, không cộng tổng | Các XML `20261020_*regression.xml` và lệnh Node được ghi trong evaluation README |
| Backend trước media gate | **1243 passed, 1 skipped**, 246,31 giây; skip là podcast export opt-in đã có phép kiểm media riêng. Lượt trước 1241 passed/1 failed/1 skipped do truy vấn test outbox thiếu ORDER BY, giữ nguyên XML | `20261020_product_final_v2_regression.xml`, `20261020_product_final_regression.xml` |
| Backend sau media gate | **1258 passed, 1 skipped**, 301,37 giây trước sửa lời nhắc retry ảnh cuối; targeted retry/podcast 27 passed/1 skipped. Đây là mốc trước lượt đóng băng dưới đây | `20261020_product_media_gates_final.xml`, `20261020_media_gate_final_targeted.xml` |
| Backend đóng băng cuối | **1259 passed, 1 skipped**, 308,48 giây; cảnh báo FAISS/NumPy còn lại. Không dùng con số này thay kiểm chất lượng hình AI hoặc kiểm production | `20261020_product_frozen_final.xml` |
| Frontend cuối | TypeScript, ESLint, production build đạt; 3982 modules. Có cảnh báo performance của build, không phải build lỗi | `npx tsc -b`, `npm run lint`, `npm run build` ngày 20/10 |
| Sơ đồ | 10/10 PlantUML qua checkonly và render SVG hợp lệ; sửa dấu kết thúc activity gây lỗi cú pháp ở flow Chat/Study | `20261020_uml_render/` |
| Dependency production | `npm audit --omit=dev`: 0 vulnerabilities sau nâng KaTeX lên 0.18.2 và override đồng nhất, theo [advisory KaTeX](https://github.com/advisories/GHSA-238p-pmpm-9mq7). Không có nghĩa toàn bộ dev dependencies sạch | `frontend/package-lock.json`, lệnh audit ngày 20/10 |

Một số probe thất bại do chính harness: selector công thức trước khi hỗ trợ toán,
request export bị harness chặn, và Chromium không cho đọc response body của download.
Đã bổ sung renderer toán, cho phép đúng export fixture và kiểm file do Chrome tải xong.
Một lần trình duyệt chờ form timeout; lần retry đạt. Hai poll bị ngắt khi restart
backend có chủ đích; job bền vững tiếp tục, không coi poll này là E2E hoàn tất.

## Sửa code trong lượt này

Mốc bên dưới là snapshot 20/10. Phần sửa video tiếp theo ngày 21/10 được ghi riêng
tại [LESSON_VIDEO_FIX_2026_10_21.md](LESSON_VIDEO_FIX_2026_10_21.md); không sửa kết quả
MP4 239,547 giây hoặc lượt thất bại cũ thành pass.
Lượt retry checkpoint ngày 21/10 đã hoàn thành 15 ảnh qua chốt mới và MP4 thực
280,084 giây, tải xuống/giải mã đạt; không phải lượt sinh kịch bản mới hoặc
chứng nhận mọi hình minh họa đúng khoa học.

- Dashboard/Analytics gửi `user.id` vào thống kê memory, không gửi literal `user` gây 403.
- Học ngay hỗ trợ GFM và toán, KaTeX không bật `trust` cho nội dung không tin cậy.
- Podcast kiểm toàn phân đoạn hội thoại, không tách câu hỏi khỏi câu trả lời;
  giữ nguyên unit khi batch/retry. Mọi khẳng định vẫn cần nguồn, không bỏ quality gate.
- Contract `study-artifact-v10` ràng buộc premise câu hỏi/recap và tăng độ dài lời dẫn
  Việt lên 115-135 tiếng/cảnh; thời lượng vẫn cần đo từ MP4 thực.
- Contract `study-artifact-v11` bổ sung ước lượng độ dài podcast khi yêu cầu 5-7 phút;
  không dùng word count thay số giây đo từ file âm thanh.
- RAG-only nhận lịch sử giới hạn dạng JSON khi câu hỏi nhắc rõ câu trả lời trước.
  Đây chỉ là dữ liệu giải tham chiếu, không là evidence hay citation mới.
- Proxy số học chỉ chấp nhận tổng cộng lặp khi số nhóm và số phần tử mỗi nhóm được
  nguồn được dẫn xác nhận; sai tổng/số nhóm/operand và nguồn khác vẫn bị chặn.
- MP4 dùng nguyên ảnh AI không phủ thêm tiêu đề/lời dẫn che hình; tiếng nằm ở audio.
- Export đo audio thật; chỉ dùng `atempo` trong khoảng 0,8-1,2, không chèn khoảng
  lặng hoặc kéo giãn cực đoan để đạt phút yêu cầu. File cũ cache không tự bị thay.
- Shot mới qua OCR text-density; retry tối đa một lần với phản hồi cụ thể nếu có
  nhiều chữ. Engine lỗi thì fail closed. Gate đã chặn frame lỗi thực tế có 8 từ
  phát hiện được; **không** chứng minh mọi ảnh còn lại đúng khoa học.
- Test outbox dùng `ORDER BY sequence` trước khi kiểm event cuối; không dựa vào thứ tự SQL ngầm định và không bỏ assertion failed/retryable.

## Đối chiếu 55 tiêu chí

`Một phần` không phải nghiệm thu toàn tiêu chí; `Test` là regression, không phải live.
Các mốc cũ chỉ là bằng chứng lịch sử, không tự chuyển thành pass bản hiện tại.

| # | Tiêu chí | Phạm vi đã kiểm / phần chưa chốt |
| ---: | --- | --- |
| 1 | Auth/session | Live đăng ký/login/logout qua form, session bị thu hồi; không kiểm mọi refresh race |
| 2 | OAuth | Test; chưa chạy IdP ngoài/restart callback |
| 3 | Workspace/role | Live owner/viewer/editor và CRUD workspace dùng riêng |
| 4 | Revoke/IDOR | Live thu hồi tức thì; kiểm ACL nhiều endpoint ở lượt trước |
| 5 | API key/rotation | Test; không xoay khóa thật của người dùng |
| 6 | Auto/catalog/429 | Live Auto Chat/Study; chưa fault-inject mọi provider |
| 7 | Scope credential | Test; chưa kiểm lỗi liên tiến trình đầy đủ |
| 8 | Upload security | Live spoof/magic/archive và 10 loại; scanner production chưa live |
| 9 | Video policy/scanner | Video upload 415; ClamAV thật chưa triển khai để nghiệm thu |
| 10 | Duplicate upload | Hai request file đã tồn tại đều 409; chưa chứng minh race tạo file mới |
| 11 | Extraction | 10 định dạng file mới; audio/YouTube/URL công khai chưa E2E trong lượt này |
| 12 | Preprocessing | Có chunk từ file mới; chưa gold-set kiểm mất nội dung |
| 13 | Index/graph | Enriched và asset/embedding thật; chưa gold graph completeness |
| 14 | Durable ingestion | 30 job DONE; không kill worker live |
| 15 | Reindex/version fence | Test; chưa reindex cạnh tranh live |
| 16 | Retrieval | Chat text/table/image thật; chưa audio retrieval live |
| 17 | Source/workspace | Nguồn chọn trong 12 prompt và workspace riêng; chưa mọi tổ hợp |
| 18 | RRF/rerank | Test và runtime; không benchmark Recall@k |
| 19 | Refusal/degradation | Refusal live; dependency timeout qua test |
| 20 | Citation/reload | SSE/save/reload thật; không thay citation entailment độc lập |
| 21 | Intent/tool | Metadata và các mode live; negation bằng test |
| 22 | Follow-up | Hai ca nối tiếp đạt trong lượt 12/12 sau sửa reference JSON |
| 23 | RAG-only | Citation/refusal live; chưa adversarial corpus đầy đủ |
| 24 | Standard RAG | Các ca đạt sau sửa trong lượt 12/12; không chứng minh mọi câu hỏi/corpus |
| 25 | LLM-only | Live ca độc lập và isolation test |
| 26 | Image | Native image và Study image thật; attached-reference generation chưa live |
| 27 | Document/Study tools | Metadata + Study queue thật; không phải mọi nhánh tool |
| 28 | Multi-tool partial failure | Test; không live fault batch có chủ đích |
| 29 | Guardrail/PII | Test; không red-team đầy đủ |
| 30 | SSE/cancel/dedup | Live stream + test; chưa ngắt mạng chủ động mọi nhánh |
| 31 | Edit/rollback | Test; chưa kill process giữa transaction |
| 32 | Persistence/cache/delete | Chat reload, Study delete bằng browser; không mọi cache race |
| 33 | Router đa tác tử | Live câu so sánh và native images |
| 34 | Biến thể Agent | Test; không benchmark khoa học các biến thể |
| 35 | DAG | Test; chưa fault-inject từng node |
| 36 | Evidence/provenance | Live nguồn văn bản/ảnh/bảng; không gold locator toàn bộ |
| 37 | Learner profile | Có live diagnostic trước đó; thiếu bằng chứng hiệu quả học tập |
| 38 | Critic | Live verification trong Chat/Study; không expert adjudication |
| 39 | Budget/usage | Test và metadata runtime; chưa đối soát hóa đơn provider |
| 40 | Recovery/lease | Test; chưa kill worker phục hồi live |
| 41 | Approval | Lượt live 20/10 trước đó tạo Study idempotent; chưa mọi reject/revoke live |
| 42 | Các lớp memory | Test; chưa full conversation -> approved fact -> graph live |
| 43 | Fact approval | Test/ACL; chưa sửa memory cá nhân thật trong lượt này |
| 44 | Memory scope | Đã sửa user scope Dashboard/Analytics; browser không còn 403 |
| 45 | 16 Study types | 15/16 một lượt; podcast retry đạt riêng, không gọi cùng lượt 16/16 |
| 46 | Study nguồn/model | Hai nguồn thật/Auto; không mọi fallback provider |
| 47 | Queue/poll/retry | Live polling, resume cùng run ID; không mọi cancel race |
| 48 | Quiz/flashcards | Live attempt/review/duplicate đã có trước đó; lượt này kiểm màn hình |
| 49 | Media | MP3 pacing copy đạt khoảng 5 phút. MP4 v10 dài 239,547 giây và ảnh có chữ lỗi; đã bổ sung pacing/OCR nhưng chưa có MP4 hoàn chỉnh từ toàn bộ ảnh qua gate mới |
| 50 | Responsive/UI | 16 route + 30 modal; không kiểm đủ 100+ item và mọi button |
| 51 | Analytics/feedback | Browser Analytics không còn 403; telemetry nhiều replica chưa chốt |
| 52 | Migration/restart | Regression và restart dev; không production rollback đầy đủ |
| 53 | SSRF/auth/rate | Private URL bị worker chặn, live auth/role; không pentest đầy đủ |
| 54 | Benchmark/expert | Hoãn theo yêu cầu; không tính vào kết luận nghiệm thu chức năng |
| 55 | Soak/load/SLO | Chưa đạt bằng chứng; có timeout healthcheck khi máy chịu tải, latency Chat cao |

## Gate còn mở

MP3 pacing copy đạt thời lượng. Hai lượt kiểm ảnh mới đều dừng ngay shot đầu với
422 sau retry vì ảnh vẫn có nhiều chữ, bao gồm lượt đã thêm phản hồi OCR. Không
persist ảnh bị loại, không có MP4 hoàn chỉnh từ policy mới; không tính gate từ
chối đúng thành video thành công. Provider CloudCode có 429, Auto chuyển Cloudflare
nhưng ảnh vẫn không qua chốt. Evidence: `20261020_media_pacing_recheck/`.
Không tiếp tục lặp vô hạn để đốt quota. Cần provider tạo ảnh tuân thủ yêu cầu hoặc
phương án minh họa có kiểm chứng, sau đó chạy lại toàn bộ ảnh và MP4.
Full regression cuối đạt 1259 test, 1 skip. Các lượt lỗi được giữ nguyên, `huhuhu`
không bị sửa, không có Study Job/AgentRun đang chạy khi chốt. 13/13 service healthy.
Ảnh minh họa vẫn cần kiểm thực tế, không chỉ OCR/hash.
Chưa chốt 55/55 hoặc
“không còn lỗi”. Chỉ kết luận các phạm vi có evidence thành công; benchmark
nghiên cứu không được chạy hay sửa số liệu trong lượt nghiệm thu sản phẩm này.

**Kết luận:** đủ bằng chứng demo các luồng đã đạt (upload, Chat, học ngay, tài
khoản và MP3 kiểm export), **chưa hoàn tất toàn sản phẩm**. Video 5 phút chưa có
bản MP4 hoàn chỉnh qua policy ảnh mới; OAuth/OTP bên ngoài, antivirus production,
soak/load và các mục chỉ mới có contract test vẫn không được đánh dấu nghiệm thu.
