# Bằng chứng pull review Agent trên THINKPAD

Ngày14/11/2026, baseline Git `bbd6809` cộng bản sửa Stop authorization ở working
tree. Không phải chứng nhận toàn bộ UAG hoặc bản triển khai máy `thuyv`.
Đọc [review](../../../../../agent-build-2026-11-13/PULL_REVIEW_THINKPAD_2026_11_14.md)
và [bàn giao](../../../../../READ_FIRST_CURRENT_WORK.md) trước khi tiếp tục.

Các file dưới đây là bản sao byte-for-byte của receipt thành công trên máy
THINKPAD; SHA-256 đã đối chiếu với file gốc. Không sửa verdict hoặc chuyển
receipt lỗi thành đạt. Chúng được đặt trong docs để có thể đưa vào Git cùng
source, không phụ thuộc các thư mục kết quả test thường bị ignore.

| File | Nguồn tính từ root / phạm vi |
|---|---|
| [stop-access.xml](stop-access.xml) | `server/evaluation/results/agent-stop-access-20261114-v2.xml`,14 pytest PostgreSQL |
| [backend-regression.xml](backend-regression.xml) | `server/evaluation/results/agent-pull-regressions-20261114-v1.xml`,651 pytest, không skip/error |
| [serving-stop.json](serving-stop.json) | `server/evaluation/results/agent-lifecycle-live-20261114-thinkpad-v2.json`,25 HTTP/DB checks, fixture cleanup0 |
| [live-agents.json](live-agents.json) | `server/evaluation/results/independent-agents-live-20261114-v1.json`,33 checks, ba lượt provider thật |
| [browser-lifecycle.json](browser-lifecycle.json) | `fe/test-results/workspace-2026-11-14T09-04-27.675Z/result.json`,23 checks bằng API/SSE doubles |
| [deployment.json](deployment.json) | `fe/test-results/deployment-2026-11-14T09-03-19.880Z.json`,14 serving FE checks |
| [fe-package.json](fe-package.json) | `server/evaluation/results/local-fe-package-20261114-v1.json`,128 files, source/bundle/image hashes, không tự restart |

Pytest dùng DB test cách ly, model actions là doubles; HTTP25 dùng root/child
synthetic và không gọi model. Browser23 yêu cầu Vite5174 để import module test;
deployment14 và E2E33 chạy static FE5173. Không cộng tổng các nhóm kiểm thành
phần trăm hoàn thành hay đồng nhất chúng với thử Google consent thật.

E2E33 mới xác nhận hai Agent dùng model/session riêng, peer task thật, file
Markdown/download, F5/history và opt-in personal Memori với embedding/provider
thật. Nó có yêu cầu gọi tool rõ ràng; không chứng minh tự chọn tool tốt trong
mọi ngữ cảnh, Stop giữa compute, durable waiting/resume hoặc long-term quality.
Session revoked/fact removed; workspace demo được giữ theo review.

Hai ảnh đã xem, từ folder E2E gốc có tiền tố ngày11 do quy ước harness lịch sử:
[desktop Memori](personal-memori.png), [group profile320](group-profile-320.png).
Không đổi tiền tố thành ngày khác trong receipt gốc. Thời điểm chạy được phân
biệt bằng label `20261114-v1` và source/receipt trong review.

Một số SHA-256 để đối chiếu bản portable:

```text
backend-regression.xml  585cc5b80f21acbc4da896b77d7a633be641c7b5ee05d8e024fb031565d19ba2
stop-access.xml         608513544b9ffd890c57ddcc8f4cd4ce9616822810abd9d16ac755285ea6fcdf
serving-stop.json       2efddfe6fac4d093064a2f4ab5533d08995a8e481fd61dbfa4ac933a7497f947
live-agents.json        38d905178db34f2726b84a196b64c1fd40bc898408bbf50a05b6eb9bd64d08a3
```

Receipt lỗi trước sửa/rerun vẫn được giữ tại máy phát sinh, không được đưa vào
bảng đạt: Stop v1 có3 fail; browser `09-02-31.814Z` dùng nhầm static origin;
HTTP `thinkpad-v1` chạy trước API readiness. Review ghi rõ lý do và cleanup.
