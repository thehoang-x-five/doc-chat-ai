# Ra soat state/cache va dieu kien bo frontend cu

Ngay: 09/11/2026. **Cap nhat moi nhat:** runtime frontend cu da go theo yeu
cau chu repo; sau do chuyen cau hinh con lai vao fe/ va xoa ca folder. Xem
[bao cao go ma](LEGACY_FRONTEND_REMOVAL_2026_11_09.md). Default 5173 dung fe/;
hai loi audit ban dau da sua. Cac phan duoi giu snapshot tung giai doan,
khong phai mo ta sau go ma; viec go ma khong dong gate nghiem thu rong.
Phan audit ban dau ben duoi duoc giu nguyen nhu snapshot lich su, khong phai
mo ta deployment hien tai.

Ket luan tai thoi diem audit ban dau: **CHUA du dieu kien xoa `frontend/`**.
Day la ra soat FE va dependency chuyen doi, khong phai nghiem thu lai toan bo
du an, 644 tieu chi hoac chat/AI/media thuc te. Khong sua runtime, Docker,
`.env`, dang nhap hoac du lieu nguoi dung trong luot nay.

## Phat hien da tai hien

### P1: Dang nhap tai khoan khac o tab B khong vo hieu hoa phien/cache tab A

- `fe/src/lib/installSessionBoundary.ts:28` chi xu ly `ocr-ink-auth` khi
  `newValue` rong. Gia tri auth moi tu tab khac bi bo qua.
- Probe dung hai tab Chrome cung origin va StorageEvent that. Tab A dang o
  tai khoan A; tab B ghi token va auth cua tai khoan B vao storage theo thu tu
  dang nhap. Tab A van giu principal A va cache cu. Probe xac nhan dang doc
  dung singleton da mount cua Vite, khong mot ban module import thu hai.
- Hau qua: storage chung va state trong RAM khong con cung danh tinh. Chua
  chung minh server bo qua ACL hay tai khoan B doc duoc DB cua A; khong duoc
  suy dien hai dieu do tu ket qua nay. Tuy vay day la blocker chot session/cache.
- Dang xuat truc tiep va dang xuat tu tab khac van hoat dong trong probe.
- Can sua: quy tac chuyen phien giua tab phai huy request/stream/cache cu,
  khong tin user ID tu storage nhu bang chung xac thuc, khong de tab cu xoa
  token cua phien moi. Test ca refresh va logout dang cho, cung user/different
  session, tai khoan khac va cac key bi xoa.

### P2: Danh sach ket qua Hoc tap cu khi roi trang roi quay lai

- `fe/src/routes/Learning.tsx:108` chi invalidate `practice` khi `active` tro
  lai true; `artifacts` o dong 110 khong duoc invalidate trong nhanh nay.
- Learning runtime duoc giu mount nen `refetchOnMount: always` khong giup.
  Trong probe: mo summary, sang Chat, doi ten summary o API fixture, quay ve
  bang sidebar; tab cu duoc giu dung nhung list van ten cu.
- Can revalidate danh sach summary va chi tiet phu hop khi active tro lai,
  giu tab va khong ghi de bai lam/ban nhap chua luu. Test ca doi ten, tao,
  xoa va thay tien do tu client khac, khong chi tool event cung tab.

## Phan da kiem dat

- Chat draft va tab ket qua Hoc tap giu qua chuyen trang.
- Dang xuat huy AbortController/stream, reset timer/Chat/Bubble/Studio,
  xoa query cache va message cache local da seed trong probe.
- Response private den muon sau logout bi chan bang AbortError.
- Private runtime unmount sau logout; logout tab khac duoc truyen sang.
- Khong co uncaught browser error hoac API fixture khong khai bao.

Browser: **18/20**, hai FAIL la hai yeu cau san pham tren, khong doi FAIL
thanh PASS. Receipt:
`fe/test-results/workspace-2026-11-09T12-21-33.461Z/result.json`.
Hash source truoc/sau bang nhau. Chi dung API doubles va tai khoan synthetic,
khong phai live auth/AI/revocation acceptance.

Luu y receipt truoc `workspace-2026-11-09T12-18-36.916Z`: cross-tab probe
da import bare Vite URL, tao singleton thu hai; khong dung ket qua cross-tab
do de ket luan san pham. Luot sau dung URL module da mount va co assert
principal ban dau. Screenshot hai tab can bringToFront truoc capture.

Da chay **tat ca 14 file `*.test.ts`: 132/132 unit test dat**:

```powershell
cd fe
$tests = rg --files src -g '*.test.ts'
node --experimental-strip-types --test $tests
npm run test:parity
node scripts/workspace-browser.mjs --state-cache-only
```

Parity dat 11 route/16 loai Study o muc cau truc. Default `npm test` van chay
119 test; 3 file sourceLibrary/memoryGraph/notebookChatDraft co lenh rieng.
Can dam bao CI/lenh gate tong chay ca ba, khong goi 119 la toan bo unit tests.

## Dependency chan xoa frontend

1. `docker-compose.yml:19` build context va dong 27 bind mount van la
   `./frontend`. Container `thedocai-frontend` dang phuc vu port 5173.
2. `docker-compose.yml:93` mount `./frontend:/frontend:ro` cho contract tests
   backend. Cac test chat_flow_contract, audit_2026_09_14 va unified_chat van
   doc tree cu. Xoa folder se gay mat frontend mac dinh va gay hong test.
3. `fe/scripts/verify-feature-parity.mjs:8` doc truc tiep `../frontend/src` lam
   baseline; can doi thanh baseline/contract da pin, khong bo assert de pass.
4. Script bao cao/acceptance/security audit con tham chieu frontend cu.
   Phan chung cu lich su giu nguyen; cac entrypoint gate hien hanh phai chuyen.
5. FE moi van la optional dev service trong `docker-compose.fe.yml`, chua
   thay default. `fe/Dockerfile` la Vite dev server; `fe/nginx.conf` chua duoc
   Dockerfile do su dung, khong duoc coi la da deploy production Nginx.
6. Cau hinh API dang chay: FRONTEND_URL port 5173; ca localhost/127.0.0.1:5174
   deu nam trong allowlist. Khong ket luan Google tren 5174 bi chan, nhung
   van can kiem lai redirect va link email tren URL duoc chon de ban giao.

## Gate truoc khi go bo

- [ ] Sua va cho hai ca FAIL state/cache thanh PASS tren cung source snapshot.
- [ ] Kiem them 401/403/404/revoke/quyen thay doi, offline/reconnect va response
      muon giua workspace; stale private data khong tiep tuc hien nhu du lieu
      dang duoc cap quyen. Kiem co query loi nhung data cu van duoc render.
- [ ] Kiem toan bo flow o fe moi: password/Google/OTP/reset, workspace, upload
      va source lifecycle, Chat/SSE/edit/cancel, memory, Notebook, planner,
      16 Study viewers va cac trang Settings. Receipt co scope rieng cho
      UI doubles va live API/provider, khong thay the lan nhau.
- [ ] Chuyen parity va contract tests sang fe hoac baseline pin tu Git;
      cap nhat runner/CI/bao cao hien hanh de khong can folder frontend song.
- [ ] Chot URL/port, chuyen Compose/build/healthcheck/mount/proxy sang fe,
      kiem reload/deep-link/OAuth/email/CORS va gioi han upload/SSE.
- [ ] Tao deployment static da kiem va asset/index cache policy, hoac ghi ro
      ban giao dev. Khong nham file nginx.conf hien co voi build da deploy.
- [ ] Giu rollback bang commit/tag/image. Kiem `.env` frontend cu truoc khi
      xoa, khong in/copy secret vao docs va khong tu y sua ignore/tracking.
- [ ] Chi xoa `frontend/` sau khi cac dependency gate tren khong con can no;
      chay lai build/test/compose khong dua vao folder cu va ghi receipt.

Chua xoa hay di chuyen `frontend/`; chua sua hai loi runtime trong luot audit.

## Cap nhat trien khai 09/11 sau audit

### Da sua va chuyen doi

- State FE: cross-tab auth thay doi se tach tab cu, xoa cache/stream/runtime
  cu nhung khong xoa token moi cua tab kia; khong nhan identity tu storage.
  Response auth den muon duoc chan theo session generation. Refresh token
  o tab khac co the dua tab cu ve login theo chinh sach fail-closed hien tai.
- Learning invalidate list va detail khi quay lai; giu mounted tabs/drafts.
- Chat xoa disk/cache khi API tra 401/403/404/410, hien loi + retry; Reader
  khong hien original/excerpt cu sau query error. Khong suy dien 503 la revoke.
- npm test tu tim toan bo file: 134/134. Them resourceAccess tests. Parity
  11 routes/16 Study types doc baseline Git SHA-256, khong doc folder cu.
  Commit pin: `743fa4628e33438ed18732fcde14347d9901092e`, 144 files, khong .env.
- Chuyen 3 backend contract suites sang fe/: 51 passed. Them CI FE (chua
  chay remote), doi quality gate/audit/report source sang FE moi. Audit npm
  la lockfile scan trong Node rieng, khong npm exec trong Nginx dang phuc vu.
- Default Compose frontend build `fe/Dockerfile.production`, Nginx container
  80 -> host 5173, khong source mount. Dev server 5174 khong doi. Index/deep
  links no-store; hashed assets immutable; /api proxy buffering off; /healthz.
  Da reload rieng frontend; khong restart backend/Celery trong luot chuyen FE.
- Compose khai bao bo mount frontend cu, them fe/src cho backend contracts.
  API container hien tai van giu mount cu den lan recreate co kiem soat sau;
  contract test luot nay dung ban fe/src copy vao container, khong mount live.
- Chi xoa 5 file test cu sau khi doi chieu noi dung bang nhau voi ban fe/:
  mathSecurity, modelDisplay, providerStatus, citationParser, sourceUrls.
  Legacy test:provider-status chuyen sang lenh fe/. Con lai runtime cu van giu.
- Khong sua Login.tsx, .env/.gitignore, RAG/chunk/embedding/scoring/ACL.
  Backend preferences/notifications trong working tree thuoc viec Cai dat
  truoc do, khong phai thay doi bat buoc de chuyen giao dien.

### Bang chung theo pham vi

| Kiem tra | Ket qua | Receipt |
|---|---|---|
| State/cache + cross-tab token moi duoc giu | 21/21, dev/API doubles | workspace-2026-11-09T12-58-14.715Z |
| Chat/Reader denial, deletion va retry | 22/22, dev/API doubles | workspace-2026-11-09T12-57-17.323Z |
| Settings | 85/85, static 5175/API doubles | workspace-2026-11-09T12-45-15.633Z |
| Learning 16 tabs | 57/57, static 5175/API doubles | workspace-2026-11-09T12-46-39.517Z |
| Sources lifecycle + read-only/bulk/multi-file | 47/47, static 5173/API doubles | sources-2026-11-09T12-49-31.597Z |
| Memory management/approval/graph | 47/47, static 5173/API doubles | workspace-2026-11-09T12-50-39.936Z |
| Notebook/import/assistant | 62/62, static 5173/API doubles | workspace-2026-11-09T12-50-50.373Z |
| Current Chat SSE/citation/edit failure/draft | 12/12, static 5173/API doubles | workspace-2026-11-09T13-03-26.670Z |
| Learning/viewers current entry point + draft precondition | 58/58, static 5173/API doubles | workspace-2026-11-09T13-04-28.563Z |
| Password + change password + old sessions revoked | 10/10, owned live local API | 20261109_fe_retirement_password_v1/probe.json |
| Google return on both loopback origins | 86/86, owned password sessions, Google doubles | 20261109_fe_retirement_google_return_v1/probe.json |
| Unit/lint/typecheck/parity/build | 134/134 unit; all exit 0; source hash unchanged | 20261109_fe_retirement_gates_v1/receipt.json |
| Static deployment/cache/API proxy/health | 14/14 | evidence/2026-11-09-fe-deployment-smoke.json |
| Backend contracts | 51 passed | evidence/2026-11-09-fe-retirement-contracts.xml |

Browser receipts nam trong `fe/test-results/<ten>/result.json`; auth va gate
receipts trong `server/evaluation/results/final_verification_campaign/`.
Evidence files o bang la `docs/research/reference-repo-reviews/evidence/`.
Cac receipt khac snapshot khong duoc cong thanh mot luot E2E chung source.
Receipt 13:03:34 cua --study-viewers-only giu 2 FAIL draft: probe go chu ngay
sau menu dong, chua xac minh da nhap du. Luot moi doi menu/nhap bang fill,
assert ban nhap truoc khi chuyen va ca hai kiem tra giu draft dat. Khong sua
logic draft de lam dep ket qua. Cac receipt Chat 12:58/12:59/13:00 va viewer
12:49 giu nguyen: co route/selector cu hoac focus race trong test harness.

### Chua du bang chung de xoa het

Con ma tran auth refresh/logout races, offline/reconnect, remote deletion /
progress va live AI/media/upload qua proxy. Chua chay lai consent Google/SMTP
that trong luot nay, chua scan image/OS va chua dien tap rollback. Build con
canh bao chunk >500 kB. Khong dong 644, benchmark hay production SLO.
Script campaign cu giu nguyen receipt/path lich su; can phan loai va chuyen
entrypoint nao con duoc dung truoc khi xoa het source runtime cu.

Rollback image cu duoc giu `thedocai-frontend-rollback:20261109`; day la image
Vite cu, khong tuong thich mapping Nginx port 80. Muon rollback phai phuc hoi
Compose frontend cu tu commit baseline va dung container port 5173; chua dien
tap. Khong ghi de tag nay bang image moi. Candidate container tam 5175 da go.
