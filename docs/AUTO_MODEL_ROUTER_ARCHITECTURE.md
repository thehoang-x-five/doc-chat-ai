# Kiến trúc Auto Model Router hiện tại

> Đối chiếu contract source bổ sung ngày 2026-10-26; model probe có ngày bên dưới giữ nguyên phạm vi lịch sử. Đây là tài liệu về **Auto chọn provider/model để sinh nội dung**, không phải `execution_mode=auto` (chọn Fast/RAG/P0-P3), router truy xuất RAG, hay `auto-image`. Source vẫn là nguồn quyết định khi tài liệu và code khác nhau.

Current catalog policy (2026-10-17): Gemini API `gemini-3.1-pro-preview` has been removed from published routes and strict selection after live calls confirmed no usable free-tier quota for the configured keys. CloudCode `gemini-3.1-pro-*` routes are distinct and remain. Historical retest sections below record the state before this removal.

Post-removal live check (2026-10-17): a fresh user-scoped catalog returned 18 routes and no `gemini-3.1-pro-preview`; strict selection of that removed ID returned no provider. Direct completion succeeded with the requested upstream ID for all 14 remaining text routes (8 CloudCode, 3 Cloudflare, Gemini Flash, Groq, OpenRouter). All four image routes generated an image. FLUX.1 Schnell returned HTTP 400 on the first call, then HTTP 200 for the same request and succeeded on a second `ImageGenerationService` call; this intermittent 400 remains unexplained and should not be interpreted as a guaranteed success rate. Focused backend regression: 193 passed, 1 skipped (host ffmpeg unavailable); frontend model-display tests: 4 passed. This is a provider/model smoke test, not a full Chat/RAG/P3 end-to-end test.

## 1. Bức tranh tổng thể

Bounded-output correction (26/10/2026, extends 19/10): Gemini non-lite requests
through 8192 output tokens send a positive bounded `thinkingBudget` even when the
runtime spec uses zero for dynamic/default thinking. The earlier threshold was
2048; a live 4800-token Study request still returned a clipped first study day.
Caller `maxOutputTokens` stays unchanged. Calibrated thinking budgets that fit the
request retain their policy; flash-lite and large dynamic requests are unchanged.
This changes no provider priority, quota or explicit model ID. Unit configuration
checks and live artifact/media evidence remain separate. Image requests continue
to forward `imageConfig.aspectRatio`.

Study task correction (19/10/2026): với đúng JSON envelope do `StudyPracticeService._build_user_message()` tạo, rule và semantic classifier chỉ đọc `user_preferences`; source và draft cũ không làm tăng độ khó hoặc chọn nhầm coding. Đây vẫn là tác vụ document tối thiểu balanced; yêu cầu thật về code/toán/đối chiếu tiếp tục được phân loại tương ứng. JSON không đúng schema/prefix giữ hành vi cũ. Nguồn và draft vẫn được gửi đầy đủ cho generation/verification; không đổi model explicit, quota, deadline hoặc quality gate. Thay đổi không tự chứng minh các lượt timeout đã hết.

Video lesson (26/10/2026): `StudyVisualService.prepare_lesson_visuals()` gọi text model
để lập các batch tối đa năm shot. Lượt này dùng `_call_llm` và scope
của chủ artifact, nhận `model_requested` (Auto khi không chọn), lưu plan theo revision.
Storyboard v14 chọn ID số nguyên cho headline/takeaway và label_ids từ các cụm
nguyên văn do server chuẩn bị, rồi dựng bố cục process/comparison/focus;
art direction explainer v1 dùng minh họa flat thay máy móc 3D. Ngân sách planner là
5000 output token/request, sửa JSON/contract tối đa một lần mỗi batch. Kiểm đủ
ID và mô tả không trùng xuyên batch trước khi publish cả plan; không lưu prefix
đạt khi batch cuối lỗi. Verifier/storyboard dùng Study text envelope để dữ liệu
JSON chứa render/draw không thể chọn image model. Đây thay cho budget v8 cũ.
Cache còn xét version phong cách; đây không phải thay đổi công thức chọn model.
Mục đích và chữ slide không được gửi để model ảnh vẽ. Renderer font Unicode ghép
chữ sau OCR lớp AI, lưu một PNG dùng chung cho preview và MP4; bước này không gọi LLM.
Đây là bước riêng sau generation/quality script; không dùng model tạo ảnh để lập plan.
Image routing vẫn do `ImageGenerationService` quản lý và có quota/fallback riêng.
Correction nhận shot bị từ chối dưới dạng dữ liệu không tin cậy; phản hồi lỗi
chỉ rõ shot/trường, cụm chữ hoặc số nhãn không khớp layout. Ví dụ JSON phải là
layout/count hợp lệ, không dùng chuỗi `process|comparison|focus` làm một giá trị.
OCR kiểm ảnh, TTS và FFmpeg không đi qua text Auto scorer.

Auto có **hai tầng**: [AIProviderManager](../server/app/services/infrastructure/ai_providers/manager.py) duyệt provider theo thứ tự; bên trong CloudCode mới chấm điểm động từng cặp model và tài khoản. Hiện **không có một bộ chấm điểm chung** so sánh CloudCode với Cloudflare, Gemini, Groq.

```text
Chat / Study / Agent truyền messages, system prompt, max_tokens, model
  |
  +-- Chọn model cụ thể --> xác định đúng provider + upstream model
  |                        lỗi: trả về, không âm thầm đổi model/provider
  |
  +-- Auto hoặc không chọn --> lấy các provider hợp lệ theo thứ tự
                               |
                               +-- CloudCode: phân loại text/code/vision
                               |   text/code: rule task + difficulty
                               |    -> semantic local khi mơ hồ và router đã sẵn sàng
                               |    -> tạo upstream candidates
                               |    -> lọc account/model theo quyền, quota, giới hạn
                               |    -> chấm điểm, gọi upstream, retry trước token
                               |   vision: capability route riêng
                               |
                               +-- Cloudflare: rule chọn model text đã được account liệt kê
                               +-- Gemini: model mặc định cấu hình
                               +-- Groq: model mặc định cấu hình
                               |
                               +-- Sau chunk đầu tiên: cấm đổi model/provider
```

Hai entry point chính là `generate_completion()` và `stream_chat_completion()`. `normalize_requested_model()` coi `None` hoặc chuỗi `auto` là Auto; ID cụ thể kích hoạt strict mode. Auto model **không** thay đổi source scope, retrieval, citation hay Critic. Từ 02/11 Chat chỉ còn luồng kết hợp; hai mode riêng đã bỏ khỏi serving API/UI.

## 2. Tầng provider: nguồn nào được thử?

1. [AIProviderConfigLoader](../server/app/services/infrastructure/ai_providers/config_loader.py) hiện chỉ đăng ký CloudCode vào `provider_configs` nếu có file tài khoản. Dù [config.py](../server/app/core/config.py) đặt `AI_PROVIDER_PRIORITY=cloudcode:0,cloudflare:1,gemini:2,groq:3`, loader hiện không đăng ký các BYOK provider qua chuỗi này. Không nên mô tả cấu hình đó như một dynamic scorer xuyên bốn nguồn.
2. `_get_available_providers(user_id)` duyệt provider cấu hình và còn khả dụng; sau đó thêm API key cá nhân theo `USER_PROVIDER_PRIORITY = (cloudflare, gemini, groq, openrouter)`. Với CloudCode đang hoạt động, thứ tự thông thường là **CloudCode → Cloudflare → Gemini → Groq → OpenRouter**, chỉ gồm các key thuộc user hiện tại. BYOK provider được khởi tạo tạm theo request; Cloudflare còn cần Account ID. Đây không phải dynamic scoring xuyên provider.
3. Cloudflare yêu cầu probe account ở trạng thái `listed`. Nếu request Auto và task thuộc tier `capable`, ưu tiên `@cf/openai/gpt-oss-20b`; nếu document hoặc fast, ưu tiên `@cf/zai-org/glm-4.7-flash`; còn lại dùng `CLOUDFLARE_MODEL` (mặc định `@cf/qwen/qwen3-30b-a3b-fp8`). Nếu model ưu tiên không được account liệt kê, thử model text hỗ trợ khác trong probe. Gemini/Groq Auto dùng model mặc định của provider, không qua CloudCode scorer.
4. Manager có thể chuyển provider sau lỗi hoặc stream rỗng **trước output**. Sau chunk đầu tiên, lỗi stream phải được trả về; không ghép hai câu trả lời khác model. `cached_provider` được ghi sau thành công nhưng `_get_available_providers()` không dùng nó để thay đổi thứ tự Chat lần sau.

**Giới hạn quan trọng:** tầng này là fallback có thứ tự, không tối ưu toàn cục theo benchmark, giá API hay p95 latency. Key hợp lệ và quota dương không chứng minh upstream đã cấp quyền gọi.

## 3. CloudCode: xác định loại request, task và độ khó

Trong [cloudcode_provider_service.py](../server/app/services/infrastructure/ai_providers/cloudcode_provider_service.py), `_detect_request_type()` phân loại `text`, `code`, `image_analysis`, `image_generation` từ user message cuối. Ảnh đính kèm được ưu tiên nhận là phân tích ảnh. Guard của Study tránh nhầm nội dung JSON/trích nguồn với yêu cầu tạo ảnh hoặc code. **Dynamic scorer chỉ chạy cho Auto text/code**; vision và tạo ảnh đi capability route riêng.

`_auto_task_profile()` xét user message mới nhất, một phần user turn trước nếu là câu follow-up ngắn, system prompt có dấu hiệu tài liệu, và image part. Text tiếng Việt/Anh được chuẩn hóa bỏ dấu (kể cả `đ`) trước khi so từ khóa. Rule nhận các tín hiệu toán (`căn bậc`, `vô tỉ`, `đạo hàm`, `square root`, `irrational`, `theorem`, biểu thức như `2+2`), code (`triển khai`, `implement`, `function`, `script`) và tài liệu (`học liệu`, `nguồn`, `source`, `PDF`, `slide`, `trang nào`); `proof of payment` không bị hiểu nhầm là yêu cầu chứng minh toán, và ngày dạng `10/18` không bị coi là phép tính. Kết quả là `AutoTaskProfile(task, difficulty, tier)`:

| Task | Dấu hiệu hiện có | Ảnh hưởng |
|---|---|---|
| `vision` | `image_analysis` hoặc image part | Không đi CloudCode text/code scorer |
| `coding` | Request type code; Python, JavaScript, debug, mã nguồn... | Có task-fit bonus cho một số model |
| `math` | Phương trình, calculate, equation... | Prove/derive/chứng minh tăng độ khó |
| `document` | Tài liệu, citation, phân tích hoặc system có `document evidence`, `[source`... | So sánh, đối chiếu nguồn tăng độ khó |
| `writing` | Viết bài, soạn, rewrite, draft... | Dùng tier; chưa có benchmark writing riêng |
| `general` | Còn lại | Có thể hỏi semantic router local nếu mơ hồ |

Độ khó là **ba mức rời rạc**, không phải xác suất học máy: `fast=0.15`, `balanced=0.55`, `capable=0.90`. Prompt dài từ 500 ký tự hoặc chứa ý kiểm chứng, đối chiếu, chứng minh, root cause, multi-step... được xếp capable. Code rất ngắn, rõ như “hello world” được ép fast. Coding/math/document/vision hoặc prompt dài từ 120 ký tự thường là balanced; còn lại fast. Các luật có thứ tự ưu tiên, nên khi prompt chứa nhiều loại từ khóa, task đầu tiên khớp có thể thắng.

`_auto_task_profile_with_semantics()` chạy khi request type là `text`, user text dài ít nhất 12 ký tự, router local đã warm, và rule ra `general`/`writing` **hoặc** user text có cả tín hiệu code và tài liệu. `router.classify()` chạy trong thread, timeout **1 giây**. Với `general`, match cần score từ **0.83**; với task đã được rule gán, cần **0.90** để tránh lật nhãn do nhiễu. Chỉ `code_generation → coding` hoặc `document_query → document` mới đổi task; tier `capable` và difficulty cũ được giữ, các case khác ít nhất `balanced/0.55`. Router được nạp nền và chạy một classification probe khi backend khởi động; nếu chưa sẵn sàng, timeout, lỗi hoặc không chắc thì giữ rule, **không gọi thêm LLM**. Xem [semantic_router.py](../server/app/services/conversation/semantic_router.py) và khởi tạo trong [main.py](../server/app/main.py).

## 4. Tạo và lọc ứng viên CloudCode

Các route đã được xác nhận không khả dụng trong lượt thử thực tế (`gemini-3-flash-agent`, `gemini-3.5-flash-low`, `gemini-3.5-flash-extra-low`) và alias trỏ đến chúng (`gemini-3-flash`, `gemini-3.5-flash`, `gemini-3.5-flash-high`, `gemini-3.5-flash-medium`) đã bị gỡ khỏi catalog, Auto, danh sách quota hiển thị và chọn thủ công. Dữ liệu quota/usage lịch sử không bị xóa để còn đối soát. Các model chỉ hết quota hoặc yêu cầu thanh toán ở provider khác không bị coi là CloudCode ngừng hỗ trợ.

OpenRouter là fallback chat text theo key cá nhân, chỉ công bố và gọi `openrouter/free` khi `/key` xác thực thành công và `/models` báo route có giá prompt/completion bằng 0, output text. Chọn thủ công giữ đúng route; Auto chỉ thử OpenRouter sau các provider hiện có, không dùng OpenRouter để tạo ảnh. Tạo ảnh vẫn qua CloudCode, Cloudflare FLUX, Pollinations (nếu cấu hình) và Stability; Hugging Face SDXL đã bị gỡ khỏi catalog, cấu hình key và image fallback vì HTTP 402. Các kết quả thử Hugging Face ở phần dưới là lịch sử trước khi gỡ, không phải trạng thái runtime hiện tại.

`_auto_model_candidates()` ghép `task_preference`, các `AUTO_MODEL_TIERS` theo thứ tự tier, rồi các route trong `MODEL_PRIORITY`; bỏ trùng, ánh xạ alias sang `cloudcode_upstream_id()`, và bỏ model ảnh. Thứ tự tạo tập/tie-break, **không phải bảng xếp hạng chất lượng**.

| Tier | Các model được ưu tiên khai báo |
|---|---|
| Fast | `gemini-3.1-flash-lite`, `gemini-3.8-flash-low`, `gemini-3.7-flash-low`, `gemini-3.5-flash-lite` |
| Balanced | `gemini-pro-agent`, `gemini-3.8-flash-medium`, `gemini-3.7-flash-medium`, `gemini-3.1-pro-low`, `gemini-3.5-flash-lite`, `claude-sonnet-4-6` |
| Capable | `claude-opus-4-6-thinking`, `gemini-pro-agent`, `claude-sonnet-4-6`, `gemini-3.8-flash-high` |

**Tên xuất hiện trong tier không có nghĩa model đó thực sự gọi được.** Mỗi cặp `(account, upstream_model)` phải qua toàn bộ điều kiện:

1. Account thuộc `current_cloudcode_account_ids` của request do [user_ai_provider_scope](../server/app/services/infrastructure/ai_providers/user_scope.py) đặt. Quyền đến từ `owner_id` trực tiếp hoặc Google ID đã xác minh khớp user, không từ email hay liên kết bắc cầu; admin giữ quyền toàn cục. Principal của request được giữ trong context và quyền trên file được kiểm tra lại ở mỗi lần chọn account, nên grant đã thu hồi không còn được dùng ở lần thử tiếp theo. Request đã gửi tới upstream không bị hủy hồi tố. Account không disabled, forbidden hoặc còn trong cooldown.
2. Chính upstream ID đó phải có trong `account.quotas` và quota hiệu lực từ `MIN_QUOTA_THRESHOLD=10%`; model không có `access_blocked_until` còn hiệu lực. `get_model_quota()` có fallback 100% cho vài đường legacy, nhưng Auto lọc bằng `has_quota_for_model()`, nên **không tự coi model chưa liệt kê là có quota**.
3. Model không thuộc `_retired_models`; `max_tokens` yêu cầu không vượt `MODEL_RUNTIME_SPECS.max_output_tokens` nếu có khai báo; cặp đã thử trong request bị loại.

Model hết quota vẫn có thể hiển thị trong `/models` để người dùng biết nó tồn tại, nhưng không đủ điều kiện Auto. Quota dương cũng có thể gặp 403 subscription. Xem [models.py](../server/app/api/v1/models.py) và [provider_availability.py](../server/app/services/infrastructure/ai_providers/provider_availability.py).

## 5. Công thức chấm điểm CloudCode

Với mỗi cặp hợp lệ, `_auto_candidate_score()` dùng:

```text
model_level = fast: 0.15 | balanced: 0.55 | capable: 0.90
fit = max(0, 1 - abs(model_level - difficulty) * 0.75)
fit = min(1, fit + 0.08) nếu model thuộc task_matches(coding/math/document)
speed = 0.5 nếu cặp account/model chưa có >= 3 lần thành công
      = 1 / (1 + avg_success_latency_ms / 4000) khi đủ mẫu
reliability = (3 + requests - failures) / (4 + requests)
cost = 1.0 cho mọi model CloudCode
w = 0.45 + 0.35 * difficulty
score = w * fit + (1 - w) * (0.4 * speed + 0.4 * cost + 0.2 * reliability)
```

`fit` là **prior cấu hình**, không phải benchmark. `speed` dựa trên latency trung bình của lượt thành công, không phải TTFT/p95; dưới ba mẫu được coi trung tính 0.5. `reliability` là tỉ lệ thành công với prior nhỏ, chưa phân biệt mức độ lỗi. `cost=1.0` là hằng số, **không làm CloudCode model nào rẻ hơn model khác** vì chưa có giá hoặc số liệu tiêu hao quota theo model được xác minh. Với fast, `w=0.5025`; balanced `w=0.6425`; capable `w=0.765`. Đây là điểm *để route*, không phải “chất lượng 0–100” hiển thị trên UI.

Ví dụ chỉ để kiểm tra công thức: prompt capable (`difficulty=0.9`), model_level capable, không có task bonus và chưa đủ mẫu latency, account/model chưa có request. Khi đó `fit=1`, `speed=0.5`, `reliability=0.75`, `cost=1`, `w=0.765`; `score=0.765*1 + 0.235*(0.4*0.5 + 0.4*1 + 0.2*0.75) = 0.94125`. Đây **không phải kết quả benchmark** của bất kỳ model cụ thể nào.

`_get_best_account()` chọn cặp điểm cao nhất. Khi bằng điểm, tie-break theo thứ tự candidate, quota cao hơn, rồi account ít request hơn. Một model có thể ở nhiều tier; `model_level` dùng capable trước balanced/fast nếu trùng. Các tier **không phải bộ lọc cứng**: model ở tier khác vẫn có thể thắng khi fit/latency/reliability đủ tốt.

## 6. Gọi API, quota, lỗi và retry

| Tình huống | Hành vi hiện tại |
|---|---|
| Thành công | Trả nội dung, ghi upstream ID và thống kê account/model; CloudCode giảm quota ước lượng sau lượt thành công. |
| 403 subscription được nhận diện | Đánh dấu account `is_forbidden`; không kết luận riêng một model hết quota. |
| 403 từ chối model rõ ràng | Lưu `access_blocked_until` khoảng một giờ cho model/account, không khóa toàn account. |
| 401/403 khác | Account cooldown khoảng năm phút; Auto có thể thử cặp khác. |
| 429 không có reset | Cooldown ngắn khoảng năm giây cho model/account. Nếu upstream báo `Resets in ...` thì dùng thời gian đó. Individual-quota error có thể khóa account tới reset. |
| 5xx | Có thể thử cặp khác trước output; **không** tự ghi quota model bằng 0. |
| Thông báo model retired | Loại model khỏi vòng chọn; không trả thông báo upstream đó như câu trả lời. |
| Đã phát chunk đầu tiên rồi lỗi | Trả lỗi stream; **không** ghép tiếp từ model/provider khác. |

CloudCode Auto loại cặp đã thử rồi chọn lại từ tập còn hợp lệ. Mặc định `max_retries=3`; `_generation_attempt_limit()` có thể tăng theo số account/model nhưng **không vượt 12**, kể cả caller truyền số lớn hơn. `AIProviderManager` áp **deadline cứng 90 giây** cho toàn chuỗi Auto provider đến khi completion hoàn tất hoặc stream phát chunk đầu tiên; upstream đang treo sẽ bị hủy. Sau chunk đầu, deadline trước-output không cắt câu trả lời nhưng lỗi stream vẫn không fallback. Retry handler có backoff; manager chỉ thử provider kế tiếp nếu còn thời gian và CloudCode chưa tạo output. Đường gọi CloudCode trực tiếp ngoài manager không thừa hưởng deadline tổng này.

Fallback CloudCode endpoint Daily → Sandbox → Prod là tầng **khác**. Transport chỉ đổi endpoint cho 404/408/5xx/network; không dùng đổi endpoint để né 400/403/429. Không nhầm fallback endpoint với xoay model/account hay fallback provider.

## 7. Người dùng chọn model cụ thể

`get_specific_provider()` ánh xạ ID sang một provider. Alias CloudCode `display_id` được `MODEL_ROUTES` chuyển sang `upstream_id` thực; chỉ account có quota/access với upstream đó mới được thử. [CloudCode wrapper](../server/app/services/infrastructure/ai_providers/cloudcode.py) đặt `auto_fallback=False`: có thể thử **account khác cho cùng model**, không âm thầm đổi model hoặc provider. BYOK cũng strict theo provider. Khi lỗi/quota, UI cần cho người dùng chọn Auto nếu muốn xoay.

Catalog `/models` và access status không bảo đảm generation live. `verified_recently` chỉ nói account từng gọi thành công upstream ID gần đây; 403, 429 hoặc hết quota vẫn có thể xảy ra sau đó.

## 8. Telemetry, bảo mật và những gì chưa có

- `_record_account_request()` ghi latency, kết quả, input/output tokens nếu có, model usage riêng của account; log nêu display/upstream ID và account ID dạng hash ngắn. `last_auto_route` chứa task, difficulty, score components, timestamp cho lượt Auto gần nhất của model đó, **không chứa prompt**. Account JSON được ghi qua file lock và atomic replace. Đây là aggregate + quyết định cuối, chưa phải event store đầy đủ theo từng request.
- Nếu deadline hủy CloudCode non-stream sau khi đã gửi request, lượt đó vẫn được ghi là thất bại trước khi cancellation được chuyển lên manager; không được tính là thành công hoặc âm thầm bỏ khỏi tỷ lệ lỗi.
- Mỗi request/job nền phải có đúng user/provider scope; quota của tài khoản khác không được trở thành ứng viên. Không suy ra quyền truy cập chỉ từ quota hoặc từ model tồn tại trong catalog.
- **Chưa có:** classifier task được train riêng; học chất lượng từ feedback người dùng; bảng benchmark cập nhật tự động; giá thật từng model CloudCode; dynamic scoring xuyên provider; p95/TTFT trong scorer; cam kết SLO cho toàn bộ chuỗi fallback. `fit` vẫn là prior tier/task do người viết cấu hình, chưa phải dự đoán chất lượng đã hiệu chuẩn theo prompt. Bất kỳ thay đổi fit/priority nào cũng cần eval và regression.
- Test mock/contract không xác minh subscription upstream, quota thật, giá API hoặc độ đúng của câu trả lời. Không được tuyên bố “mọi model gọi được” chỉ vì test unit đạt.

### Trạng thái các hướng nâng cấp tiếp theo

| Hạng mục | Trạng thái sau thay đổi này | Điều kiện để làm đúng bước tiếp |
|---|---|---|
| Fit theo prompt | **Một phần:** semantic local có thể sửa nhãn writing hoặc code/tài liệu mâu thuẫn; `fit` model vẫn là tier/task prior thủ công | Tạo tập prompt có nhãn task/độ khó và kết quả chất lượng theo từng model; hiệu chuẩn, kiểm thử trên split giữ lại trước khi thay prior |
| Retry kéo dài | **Đã xử lý cho AIProviderManager Auto:** tối đa 12 lượt CloudCode, hard deadline 90 giây tới completion/token đầu | Theo dõi timeout thực tế; đường gọi trực tiếp CloudCode và stream sau token có timeout riêng của transport, không thuộc deadline này |
| Semantic chỉ chạy cho general | **Đã mở rộng có kiểm soát:** thêm writing và prompt có cả code/tài liệu; ngưỡng 0.90 khi rule đã gán task | Đo false-positive trên prompt Việt/Anh; không ép semantic cho task math/vision vì router chưa có nhãn phù hợp |
| Scoring xuyên provider | **Chưa bật** | Thu cùng định nghĩa về task quality, entitlement, độ trễ và chi phí theo từng provider; bảo vệ chính sách không tự tiêu BYOK có phí |
| Cost cố định | **Chưa thay:** CloudCode `cost=1.0` cho mọi model | Có nguồn giá/Neurons/quota-consumption được xác minh, phiên bản hóa và cập nhật; không lấy nhãn free/quota còn lại làm giá |
| TTFT/p95 | **Chưa dùng trong scorer** | Ghi thời gian tới token đầu, phân vị theo model/account với cửa sổ và đủ mẫu; không thay latency trung bình bằng số liệu quá ít |

## 9. Ví dụ end-to-end

1. **“Xin chào”, model Auto:** rule cho `general/fast/0.15`, rồi CloudCode lọc và chấm cặp; nếu chưa có output mà CloudCode lỗi, manager mới thử BYOK theo thứ tự. Nhưng nếu ChatPipeline trả lời greeting trực tiếp trước provider thì **không có cuộc gọi Auto**.
2. **“Đối chiếu ba tài liệu và kiểm chứng các mâu thuẫn”, model Auto:** rule thường cho `document/capable/0.90`. RAG/Agent quyết định evidence và prompt riêng; model router chỉ chọn engine sinh nội dung, không đảm bảo citation đúng.
3. **Chọn `claude-sonnet-4-6`:** chỉ upstream model đó trong CloudCode; account A lỗi có thể thử account B có cùng model, không chuyển sang Gemini/Cloudflare.
4. **Prompt đính kèm ảnh:** route vision riêng; công thức mục 5 không chạy. Tạo ảnh đi [ImageGenerationService](../server/app/services/generation/image_generation_service.py) và `auto-image` riêng.

## 10. Bản đồ source và kiểm chứng

| Chủ đề | Source/test |
|---|---|
| Provider order, strict/Auto, stream boundary | [manager.py](../server/app/services/infrastructure/ai_providers/manager.py), [test_ai_provider_manager_auto.py](../server/tests/test_ai_provider_manager_auto.py) |
| Task, tier, score, quota, retry CloudCode | [cloudcode_provider_service.py](../server/app/services/infrastructure/ai_providers/cloudcode_provider_service.py), [test_cloudcode_auto_router.py](../server/tests/test_cloudcode_auto_router.py) |
| Account usage và last decision | [test_cloudcode_usage_tracking.py](../server/tests/test_cloudcode_usage_tracking.py) |
| Catalog, access status | [models.py](../server/app/api/v1/models.py), [test_model_availability.py](../server/tests/test_model_availability.py) |
| User key và account scope | [user_scope.py](../server/app/services/infrastructure/ai_providers/user_scope.py), [user_api_key_store.py](../server/app/services/auth/user_api_key_store.py) |
| Provider config | [config_loader.py](../server/app/services/infrastructure/ai_providers/config_loader.py), [config.py](../server/app/core/config.py) |

Tài liệu này mô tả runtime, **không phải chứng nhận live E2E mọi model/account**. Cần probe có kiểm soát và benchmark khóa riêng trước khi kết luận về entitlement, chất lượng, tốc độ hoặc chi phí thực tế.

## 11. Live smoke test 17/10/2026

Đã dùng một phiên đăng nhập đang hoạt động và các provider/key mà người dùng đó được phép dùng. Catalog `/api/v1/models` ban đầu liệt kê 24 model. Với 19 model text/thinking, gọi `AIProviderManager.generate_completion()` ở chế độ chọn model cụ thể (không fallback sang model khác), prompt ngắn và `max_tokens=96`, timeout 35 giây/model. Qwen được thử lại với `max_tokens=512` vì lần đầu trả nội dung rỗng. Với 5 model ảnh, gọi HTTP `POST /api/v1/images/generate` với đúng model, một ảnh và prompt đơn giản; chỉ xác nhận payload ảnh không rỗng, không đánh giá chất lượng hình. Không thử mọi tài khoản CloudCode hay mọi prompt.

| Provider | Model | Kết quả live |
|---|---|---|
| CloudCode | `claude-opus-4-6-thinking` | Đạt |
| CloudCode | `claude-sonnet-4-6` | Đạt |
| CloudCode | `gemini-3-flash-agent` | Không đạt: upstream báo `MODEL_UNAVAILABLE` |
| CloudCode | `gemini-3.5-flash-high` | Không đạt: không còn account đủ điều kiện sau cooldown |
| CloudCode | `gemini-3.5-flash-medium` | Không đạt: upstream báo `MODEL_UNAVAILABLE` |
| CloudCode | `gemini-3.5-flash-low` | Không đạt: upstream báo `MODEL_UNAVAILABLE`; lần thử lại bị cooldown |
| CloudCode | `gemini-3.1-flash-lite` | Đạt |
| CloudCode | `gemini-3.5-flash-extra-low` | Không đạt: không còn account đủ điều kiện sau cooldown |
| CloudCode | `gemini-3.5-flash-lite` | Đạt |
| CloudCode | `gemini-3.8-flash-high` | Đạt |
| CloudCode | `gemini-3.8-flash-low` | Đạt |
| CloudCode | `gemini-3.8-flash-medium` | Đạt |
| CloudCode | `gemini-3.8-flash-tiered` | Đạt |
| Cloudflare | `@cf/qwen/qwen3-30b-a3b-fp8` | Đạt khi thử lại với 512 output tokens; lần đầu 96 tokens trả rỗng |
| Cloudflare | `@cf/openai/gpt-oss-20b` | Đạt |
| Gemini API | `gemini-3.1-pro-preview` | Không đạt: HTTP 429, quota/plan hiện tại |
| Cloudflare | `@cf/zai-org/glm-4.7-flash` | Đạt khi thử lại; lần đầu trả rỗng |
| Gemini API | `gemini-3.6-flash` | Đạt |
| Groq | `openai/gpt-oss-120b` | Đạt |
| CloudCode image | `gemini-3.1-flash-image` | Đạt, một payload ảnh |
| Cloudflare image | `@cf/black-forest-labs/flux-1-schnell` | Đạt, một payload ảnh |
| Cloudflare image | `@cf/black-forest-labs/flux-2-klein-4b` | Đạt, một payload ảnh |
| Hugging Face image | `stabilityai/stable-diffusion-xl-base-1.0` | Không đạt: upstream HTTP 402 Payment Required |
| Stability image | `stable-diffusion-xl-1024-v1-0` | Đạt, một payload ảnh |

Tổng cộng **17/24 model sinh được nội dung trong phép thử này** (13/19 text, 4/5 ảnh). Bảy model không đạt không đồng nghĩa cùng một lỗi: CloudCode có model upstream đã nghỉ hoặc đang cooldown; Gemini Pro thiếu quota; Hugging Face yêu cầu thanh toán. Tại thời điểm smoke test trước bản sửa trạng thái, catalog đã chuyển năm CloudCode model trên sang `no_quota`, nhưng Gemini Pro vẫn hiện `available` dù call trả 429 và Hugging Face vẫn hiện `key_verified` dù call trả 402. Sự lệch trạng thái BYOK này là lý do triển khai thay đổi ở mục tiếp theo; số liệu 17/24 vẫn là kết quả lịch sử, không phải kiểm chứng lại toàn bộ model sau bản sửa.

Chat Auto E2E riêng: tạo conversation trong workspace thử nghiệm, gửi `POST /api/v1/chat/stream` với `llm_only=true`, `model=auto`, câu hỏi `What is 2 + 2? Reply with just the number.`. HTTP 200; SSE có `token`, `metadata`, `saved`, `done`, không có `error`; đáp án `4`, metadata ghi `provider=cloudcode`, `model=gemini-3.8-flash-medium`, khoảng 9.6 giây. Đây là smoke test một lượt, **không** chứng minh Auto luôn chọn tối ưu, fallback mọi nhánh hoặc chất lượng trên RAG/P3.

### Trạng thái model và làm mới cấu hình

API key được kiểm tra bằng endpoint liệt kê model; thành công chỉ xác nhận **kết nối hợp lệ**, không xác nhận quota sinh nội dung. Catalog phân biệt `listed_unverified` với `available` sau một lượt gọi thành công gần đây. CloudCode dùng thành công thực tế của account/upstream ID. Với BYOK, kết quả sinh text/ảnh được lưu trong Redis theo user + provider + model + fingerprint của credential: thành công 15 phút, rate limit 2 phút, hết quota 5 phút, yêu cầu thanh toán hoặc upstream ngừng hỗ trợ 30 phút. Lỗi mạng/timeout không bị suy diễn thành hết quota. Một model lỗi không làm các model khác trong cùng provider bị gắn trạng thái tương tự. Hết TTL, catalog trở về chưa xác minh nếu provider vẫn liệt kê model; không chạy generation hàng loạt chỉ để hiển thị danh sách.

AIConfig bỏ cache query cũ và chờ GET `/models?refresh=true` cùng `/apikeys?refresh=true` sau lưu/kiểm tra/xóa API key hoặc thay đổi CloudCode account. Thẻ key hiện "Kết nối hợp lệ"; badge model hiện trạng thái lượt gọi hoặc "Chưa xác minh lượt gọi". `available=true` với `listed_unverified` vẫn chỉ có nghĩa model đủ điều kiện để người dùng **thử chọn**, không phải lời hứa có quota. Điều này sửa nhãn sai gây hiểu nhầm nhưng không cấp thêm quota cho Gemini Pro hay Hugging Face.

### Retest 7 model ngày 17/10/2026

Chạy lại bảy model từng không đạt bằng lựa chọn model thủ công trong cùng scope người dùng; không fallback sang model khác. **0/7 đạt**. Lượt thử này nhận `MODEL_UNAVAILABLE` khi gọi `gemini-3-flash-agent`, `gemini-3.5-flash-medium` và `gemini-3.5-flash-low`. `gemini-3.5-flash-high` và route trực tiếp `gemini-3.5-flash-extra-low` không có account còn đủ quota nên **không thực hiện lượt gọi upstream mới**. Ánh xạ thực tế: High -> `gemini-3-flash-agent`, Medium -> `gemini-3.5-flash-low`, Low -> `gemini-3.5-flash-extra-low`. Bản ghi từ lượt gọi trước trong cùng ngày cũng có `model_unavailable` cho cả ba upstream này, vì thế cả năm tên hiển thị đều được catalog đánh dấu `upstream_unavailable` sau khi kiểm tra bản ghi. `gemini-3.1-pro-preview` qua Gemini API bị giới hạn free-tier bằng 0 (quota/plan, không phải key sai). Hugging Face SDXL bị HTTP 402, yêu cầu thanh toán.

Trước phép thử, catalog trong tiến trình thử liệt kê cả bảy là `listed_unverified`. Sau phép thử, Gemini Pro chuyển `no_quota`, Hugging Face chuyển `payment_required`; năm route CloudCode về quota 0. Retest phát hiện lỗi phân loại CloudCode: model upstream nghỉ vẫn bị gọi chung là `no_quota`. Catalog hiện đọc mã `model_unavailable` mới nhất được lưu theo upstream ID và trả `upstream_unavailable` khi không có account đủ điều kiện; route chỉ thiếu quota mà không có bằng chứng upstream nghỉ vẫn là `no_quota`. Kiểm tra catalog từ tiến trình mới sau khi sửa xác nhận năm route CloudCode là `upstream_unavailable`, Gemini Pro là `no_quota`, Hugging Face là `payment_required`, tất cả `available=false`. Đây là test có phạm vi một người dùng và thời điểm cụ thể, không chứng minh mọi account hoặc lần gọi sau đều thất bại.

### Live model retest (2026-10-17, after OpenRouter replacement)

One configured user's refreshed catalog listed 19 routes: 8 CloudCode text, 3 Cloudflare text, 2 Gemini API text, 1 Groq text, 1 OpenRouter text, and 4 image routes (CloudCode, two Cloudflare FLUX, Stability). One strict generation call per route returned **18/19 nonempty results**; all four image routes returned an image. The only failure was Gemini API `gemini-3.1-pro-preview`: all four configured keys received HTTP 429 with free-tier request/input-token limits of zero. A later fresh catalog marked this route `no_quota` and `available=false`; it did not disable Gemini API `gemini-3.6-flash`, which passed. OpenRouter `openrouter/free` passed direct completion and streaming with the newly configured user key.

All 14 text routes that passed direct completion also passed strict SSE streaming with the requested upstream model. Auto completion and Auto SSE initially failed before any provider call because the backend container runs Python 3.10 while the manager used Python 3.11's `asyncio.timeout`. The six deadline blocks now use the installed `anyio.fail_after`; a regression test removes `asyncio.timeout` to cover the Python 3.10 runtime. Both Auto paths then passed live, selecting `gemini-3.1-flash-lite`. Focused provider/model/image regression: **192 passed, 1 skipped** (host `ffmpeg` unavailable). One Groq catalog refresh temporarily omitted its route; a direct probe and three subsequent forced probes all listed it, so the transient cause is not established. These checks call the provider manager and image service in the real user scope; they are not a full Chat API/RAG/P3 end-to-end audit.
