# Go Runtime Frontend Cu - 09/11/2026

## Ket qua

Da go **143 file tracked** cua app `frontend/`, gom toan bo `src`, `public`,
package/lockfile, Dockerfile va cau hinh build. Da xoa `node_modules`, `dist`,
thu muc rong va tsbuildinfo cu. Chi con mot app hien hanh: **`fe/`**.

**Cap nhat theo yeu cau tiep theo:** thu muc `frontend/` da xoa hoan toan.
`.env` va `.env.example` chuyen byte-for-byte sang fe/, khong ghi de file co
san. Moi ignore rule cu da co trong fe/.gitignore, giu nguyen ban nay; README
cu chuyen thanh fe/LEGACY_FRONTEND_RETIREMENT.md, khong ghi de README moi.
Vite local co the nap fe/.env; Docker van loai .env khoi build context.
`server/.env` va `fe/src/routes/Login.tsx` khong thay doi. Khong in gia tri env.

Khong sua RAG, parser/chunk/embedding, scoring, DB schema, provider key,
workspace/data hoc that hay job status trong luot go nay. Khong restart
backend/worker; port mac dinh **5173**, dev **5174** khong doi.

## Can cu go ma

- Doi chieu **144 file baseline** voi file thay the trong fe/; nam file da
  chuyen chuc nang co mapping rieng (Dashboard -> Learning, MemoryManagement /
  useMemori / FactManagementPanel -> MemorySidebar + NotebookNotes,
  KnowledgeGraphView -> MemoryGraph). Dockerfile cu -> Dockerfile.production.
  Giu `.gitignore` cu nen so file tracked xoa la 143, khong phai 144.
- Baseline commit `743fa4628e33438ed18732fcde14347d9901092e`, SHA-256 tung
  file; khong co .env. Parity van doc Git, khong phu thuoc source cu tren disk.
  Capture script khong cho ghi de manifest da pin. CI can Git history day du.
- 15 browser probes chi danh cho UI cu duoc gan `legacy_frontend_guard.mjs`:
  tu choi truoc test side effects neu khong o legacy checkout co opt-in.
  Historical closeout/batch cung tu choi truoc khi tao/sua bang chung.
  Khong doi path cua receipt cu thanh fe/ va khong tu tang tick 644.
- Compose/gate/contract/report generator hien hanh dung fe/. Service Docker
  van ten `frontend` de tuong thich, khong co nghia source folder cu con chay.
  API container cu van giu bind mount `/frontend` den lan recreate co kiem
  soat sau; path do chi con cau hinh. Contract tests dang doc `/fe/src` copy
  snapshot tu luot chuyen FE, khong dung source frontend cu hoac mount fe live.

Mapping file/checksum la **kiem cau truc**, khong chung minh moi hanh vi /
noi dung AI tuong duong. Cac gate san pham rong con mo trong plan.

## Kiem Tra Sau Xoa

Tat ca duong dan evidence duoi day tinh tu
`docs/research/reference-repo-reviews/evidence/`.

| Kiem tra | Ket qua | Evidence |
|---|---|---|
| Runtime gone, Compose/CI/current contracts, guarded historical tools | 28/28 | `2026-11-09-fe-removal-boundaries.json` |
| Pinned Git file map -> fe/ | 144 files verified | `2026-11-09-fe-removal-file-map.json` |
| Unit tests | 134/134 | Gate receipt + `20261109_post_legacy_removal_v1/tests.log` |
| Lint/typecheck/parity/build | All exit 0; source hash unchanged | `2026-11-09-fe-after-removal-gates.json` |
| Backend FE contracts | 51 passed, 1 warning | `2026-11-09-fe-after-removal-contracts.xml` |
| Current Chat citation/SSE/edit failure/sidebar/draft | 12/12 browser/API doubles | `fe/test-results/workspace-2026-11-09T16-23-05.170Z/result.json` |
| Static deep-links/cache/API proxy/health | 14/14 | `2026-11-09-fe-after-removal-http.json` |
| Docker build tu fe/ sau xoa source cu | Success | `2026-11-09-fe-after-removal-image.json` |

Gate log goc:
`server/evaluation/results/final_verification_campaign/20261109_post_legacy_removal_v1/`.
Browser receipt o bang tinh tu root repo, khong tinh tu evidence directory.
Negative CLI test xac nhan `finalize_verification_campaign.py closeout` thoat
code 2 voi thong bao nghi su dung, truoc khi thay ledger/checklist.

Image moi: `thedocai-fe-after-retirement:20261109`. Build con canh bao chunk
>500 kB va glob deprecated; chua scanner/advisory triage lai. Service dang
phuc vu ban tinh fe/ da chuyen truoc do va healthy; khong can reload service
chi vi go code khong con duoc dung. Image rollback cu van giu nguyen.

## Tiep Theo

Lam Agent theo **docs/IMPLEMENTATION_PLAN.md**, bat dau BUILD-01..03:
DTO/migration/API target, feature flags va requirement map. Chi sua UI trong
fe/. Khong khoi phuc app cu, khong ghep backend cua repo tham khao vao runtime.

FE-RETIRE-06 ghi nhan viec go ma theo yeu cau, **khong dong** FE-RETIRE-01..05,
BUILD Agent, 644 tieu chi, benchmark hay production SLO. Auth race rong,
offline/reconnect, remote delete/progress, live AI/media/upload, consent/mail
va rollback drill van can bang chung rieng. No la backlog kiem chung, khong
phai ly do can giu them mot cay ma UI khong con phuc vu.

## Cap Nhat Xoa Ca Folder

Chu repo yeu cau chuyen moi file con lai vao fe/ va xoa ca frontend/.
Da thuc hien, kiem byte-identical khi move .env/example, khong ghi de file
dich; noi dung con khop ban tracked trong Git. README cu doi ten de tranh
ghi de README fe/, ignore rules duoc giu bang ban fe/.gitignore da co du.
Khong them ignore env hoac tu stage/commit. Folder frontend/ khong con ton tai.

Sau di chuyen: removal boundaries **31/31**, unit **134/134**, lint/typecheck/
parity/build exit 0. Vite nap cau hinh va goi API health 200, CORS chap nhan
origin dev 5174. Deployment hien tai 5173 van **14/14** HTTP smoke, khong
restart backend/worker hay doi gia tri env. Docker loai .env khoi build context;
build local co the nap no, khong dong nhat hai loai build.

Receipt moi (cung evidence directory o tren):
`2026-11-09-fe-folder-removal-boundaries.json`,
`2026-11-09-fe-folder-removal-http.json`,
`2026-11-09-fe-folder-removal-gates.json`.
Full gate logs: `20261109_final_frontend_folder_removal_v1` trong thu muc
campaign results. Receipt 28/28 o bang truoc la snapshot truoc khi chuyen env;
khong sua no thanh 31/31. Server .env, Login.tsx va fe/.gitignore khong doi.
