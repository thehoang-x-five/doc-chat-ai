# Khung hinh explainer - 21/10/2026

Cap nhat follow-up: 23/10/2026. Bao cao giu ngay tao de khong doi cac link cu.

## Yeu cau va pham vi

Nguoi dung chon mau slide giai thich co tieu de, nhan va so do theo noi dung,
khong phai hinh may moc 3D trang tri. Anh concept tao trong chat chi la mau
phong cach, khong phai dau ra runtime hay ket qua kiem thu cua du an.
Day la renderer rieng cua TheDocAI, khong goi NotebookLM va khong khang dinh
sao chep kien truc noi bo cua Google.

## Flow hien tai

`Narration da kiem -> Storyboard v8 (source IDs + direct label quotes) -> AI illustration -> OCR -> Unicode composition -> PNG chung cho UI/MP4`.

- Planner nhan tung doan narration, title canh va ngon ngu; tra description,
  composition, purpose va slide spec. Cac kieu: process (hai den bon nhan),
  comparison (hai nhan), focus (mot den bon nhan).
- Server tao toi da 32 source spans cho moi mang headline/takeaway.
  Headline/takeaway dung ID so nguyen, khong nhan bool/float/chuoi/ngoai pham vi.
  Labels la quote toi da 64 ky tu tu narration, khop chuoi token khong phan biet
  case, roi khoi phuc chu goc. Khong bo dau hay xoa toan tu de ep khop; paraphrase
  hoac so lieu khong ton tai trong nguon bi loai. Cach nay tranh ca model phai
  dem vi tri tu va label bi cat giua cum tu do chunk dai co dinh. Kiem NFC,
  whitespace, do dai, cardinality va nhan khong trung van giu nguyen.
  V8 bo danh sach label n-gram goi y vi no thien model ve cum tu cut. Model chon
  quote truc tiep tu narration, backend van khoi phuc nguyen van tu nguon.
- Chu gan nguon khong tu chung minh quan he/so do dung. Khong suy ra comparison
  hay quan he nhan qua da duoc entailment-check chi vi cac tu co trong nguon.
- Planner output budget `min(14000, max(8192, shots * 700))`; toi da mot lan sua
  JSON/contract. Van sai thi fail closed, khong publish plan chua qua kiem.
- Parser thu strict JSON roi dung `json_repair` da co trong repo cho loi cu phap.
  Sau repair van kiem du moi shot/truong/ID/bocuc; parse mode duoc luu.
  Mo ta noi bo duoc gioi han 80-1200 ky tu, composition 30-400, purpose 30-300
  de chap nhan minh hoa chi tiet; khong tang gioi han chu tren slide.
  Chi gop duplicate echo neu toan bo object giong het, luu so luong echo; khong
  chon mot trong hai noi dung xung dot, khong dien shot thieu.
- Prompt AI dung flat editorial ink, mau teal/coral/cobalt/yellow, doi tuong
  phu hop chu de. Khong ve chu, so, cong thuc hoac may moc 3D vo can cu.
- OCR `lesson-image-text:v2` kiem anh AI truoc composition, giu nguyen retry
  mot lan va fail-closed khi engine khong kha dung. Khong tat OCR de cho chu qua.
- `study_lesson_slide.py` dung font Unicode, wrap va thu co chu trong gioi han;
  khong cat mat noi dung. Khong vua thi bao loi thay vi chen len vung khac.
  Chu Unicode/so/bieu thuc thuong duoc ve dung font; LaTeX/dollar/backtick markup
  khong duoc hien nhu van ban tho. Chua co renderer LaTeX rieng.
- Giu tron foreground minh hoa bang contain sau trim vien gan trang. Text nam
  o vung rieng: tieu de tren, nhan ben duoi hoac ben phai, takeaway duoi cung.
- PNG 1280x720 da ghep chu duoc luu o key shot cu; UI va MP4 cung dung frame do.
  Export khong ghep lai chu. Frontend va API GET anh dung no-store, tranh cache
  mot gio cua URL mutable sau regeneration. Khong doi SSE/schema/dependency.
- Cache plan xet revision/art version; prompt v5 gom spec/renderer version.
  Asset luu `illustration_hash` (lop AI), `image_hash` (PNG da ghep), `slide_render`,
  storyboard, provider/model va scope OCR `ai_illustration_before_composition`.
  Nhan khac nhau khong duoc che anh AI trung, ke ca ghi dong thoi.
- Giu row-lock merge, stale revision fence, image quota handling va gate A/V
  hien co. Artifact/video cu khong bi tu doi; tao lai anh moi vo hieu MP4 cache.
  Job moi dung 15-20 shot. Artifact legacy mot anh/canh khong tu migrate; nut
  regenerate cua nhanh legacy van giu contract cu.

## Kiem chung

- Regression v3 truoc source-reference follow-up: 322 passed, 1 skipped
  (`20261021_explainer_regression_final.xml`; moc file da chay xong sau lan ngat).
- `20261021_explainer_live/`: planner JSON loi, chua co anh; them mot correction
  va ngan sach toi thieu lon hon. Giu bang chung that bai.
- `20261021_explainer_live_v2/`: hai anh that da OCR/composition thanh cong,
  anh thu ba loi quota/billing. Ket qua tong la failure, khong tinh 3/3. Da xem
  ca hai anh kich thuoc day du: chu VI ro, tach vung minh hoa/nhan/takeaway.
- `20261023_explainer_live/`: planner v3 van paraphrase chu va bi chan sau mot
  correction. Do do doi sang source-span references v4, khong noi gate.
- `20261023_explainer_live_refs/`: v4 reference dung contract nhung JSON chua
  parse duoc sau correction. Tang output allowance toi thieu len 8192 va yeu cau
  JSON gon hon; day la sua ngan sach planner, khong doi Auto/provider toan cuc.
- `20261023_explainer_live_refs_v2/` van loi cu phap. Lan co raw responses
  `20261023_explainer_live_final/` cho thay du ngoac dong va mo ta noi bo vuot
  gioi han cu. Parser repair va gioi han prompt noi bo moi xu ly duoc response
  dau voi du ba shot; response thu hai van bi loai vi comparison co bon nhan.
  Day la replay phan tich loi, khong phai ba anh live thanh cong.
- Cache follow-up: `20261023_explainer_image_cache.xml` co 35 passed, gom hai ca
  scene/shot cung URL tra byte moi, no-store va van goi workspace ACL.
- V4 `20261023_explainer_live_verified/` tao du 3/3 anh that, nhung xem truc tiep
  cho thay nhan theo chunk co dinh van dai/cuoi cum tu chua tu nhien. Khong coi
  OCR pass la phe duyet tham my. V5 word-range selection bi model chon khoang
  qua dai; ban thu do khong duoc giu lam contract hien tai.
- V6 `20261023_explainer_short_phrase_live/` planner da pass hai lan attempt,
  nhung image generation loi quota. Vi chon ID nhan van co the cho cum tu kem
  tu nhien, V7 dung short source quotes va khoi phuc case goc, khong chap nhan
  noi dung ngoai nguon. Headline/takeaway van dung strict ID.
- Build frontend sau no-store: `npm run build` thanh cong; co canh bao profiling
  thoi gian plugin cua Vite. Day khong phai browser mutation E2E.

## Ket qua chot 23/10

| Pham vi | Ket qua | Evidence |
| --- | --- | --- |
| Renderer, planner/source matching, OCR, concurrency, cache API, quality, export/audio/FFmpeg va regression lien quan | 369 passed, 1 skipped; khong failure/error | `20261023_explainer_final_verified.xml` |
| Live planner code cuoi V8 | Du ba shot, mot call, source quotes hop le; gop mot echo giong het | `20261023_explainer_final_verified_plan/evidence.json` |
| Live image smoke truoc chot labels | 3/3 anh V4; khong gan cho V8 | `20261023_explainer_live_verified/evidence.json` |
| Live V8 image/video moi | Chua kiem duoc: image quota/billing khong kha dung sau cac luot anh truoc | Cac failure image smoke duoc giu nguyen |
| Typography replay V8 | Ba khung chu moi tren crop minh hoa AI da tao, khong goi provider anh | `20261023_explainer_typography_replay/` |
| Frontend | `npm run build` va `npx tsc -p tsconfig.app.json --noEmit` dat | Tool outputs cua luot follow-up |
| Ruff | Dat trong pham vi Python thay doi; chay tren host, container khong cai Ruff | Lenh scope ben duoi |
| Flow 09 | PlantUML checkonly va SVG render | `20261023_explainer_uml/` |

Ca pytest skip la live podcast opt-in, khong phai thieu FFmpeg. Cac test encoder
MP4 du dai chay trong Docker voi fixture; khong goi do la video AI moi. Day la
regression theo pham vi, khong phai luot toan backend hay browser mutation E2E.
Khong cong cac luot test lap nhau thanh tong coverage. Ket qua cu 355/366 test
hoac luot thu V5 co failure la snapshot rieng; ket qua chot nam o XML tren.

Planner cuoi dung CloudCode `claude-sonnet-4-6`, parse strict, metadata
`identical_duplicates_ignored=1`. Nhan da doc lai gom `mini-batch`, `bo nho chinh`,
`kich thuoc mini-batch`, `trich xuat dac trung`, thay vi sentence prefix bi cut.
Source hashes trong evidence khop cac file da kiem:

- Visual service: `7c35dd271ce25ab685cf26e34b384b26b89de737efab43f4ce371bc89b673088`.
- Renderer: `0865de98c6114c711066200bbe31fd6ac18e7fb88d0b2af2b49acda5ee2c2b3b`.

Typography replay chi kiem bo cuc/chu: minh hoa duoc cat tu vung khong chu cua
anh V4, sau do ghep V8 spec. Khong coi no la anh tao moi dung V8 art prompt,
khong chung nhan moi quan he giua nhan va hinh. Can quota anh kha dung de chay
lai du 15-20 anh, UI va export MP4 that truoc khi ket luan E2E media moi.

Lenh regression (tu repo root):

```powershell
docker compose exec -T backend pytest -q tests/test_study_lesson_slide.py tests/test_study_lesson_video.py tests/test_study_visual_concurrency.py tests/test_study_audio_export.py tests/test_study_export_recovery.py tests/test_study_artifact_render_contract.py tests/test_study_quality_service.py tests/test_study_flashcard_response.py tests/test_study_evaluation_provenance.py tests/test_cloudcode_image_aspect_ratio.py --junitxml=evaluation/results/20261023_explainer_final_verified.xml
ruff check server/app/services/study/study_lesson_slide.py server/app/services/study/study_visual_service.py server/app/api/v1/study.py server/tests/test_study_lesson_slide.py server/tests/test_study_lesson_video.py server/tests/test_study_visual_concurrency.py server/tests/test_study_export_recovery.py server/evaluation/lesson_art_direction_probe.py
```

Evidence theo luot nam trong `server/evaluation/results/`. Ket qua sample ba
canh khong phai full video 15-20 shot, full UI regression hay danh gia chuyen gia.

## Tai lieu

Cap nhat AGENTS, inventory, API, Auto architecture (chi buoc planning), manual
test, Flow 09, evaluation guide, index docs va bao cao tuan. Bao cao 3D truoc do
giu nguyen la snapshot lich su. Chua the ket luan 100% dep/dung cho moi chu de.
Da restart backend va worker Study khi khong co task active; ca hai healthy,
`GET /api/health` tra 200, frontend dang chay tai `http://localhost:5173`.
Khong thay schema, key/account, rebuild image hoac dong goi lai cac DOCX/ZIP
ban giao da dong bang truoc follow-up nay.
