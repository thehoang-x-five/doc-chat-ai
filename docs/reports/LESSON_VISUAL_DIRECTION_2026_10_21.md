# Nang chat luong hinh video - 21/10/2026

Snapshot nay ghi phong cach minh hoa 3D truoc khi nguoi dung chot huong slide
giai thich. Runtime moi dung storyboard v3 va renderer chu; xem
[Explainer frames](./LESSON_EXPLAINER_FRAMES_2026_10_21.md).
Khong coi ba anh trong bao cao nay la ket qua cua pipeline slide moi.

## Pham vi

Nguoi dung phan hoi anh bai giang qua don gian. Prompt cu ep thanh khoi va hinh
trong, nen OCR/duration pass khong du de ket luan hinh dep hay day hoc tot.
Thay doi nay nam o `StudyVisualService`, khong viet lai Chat/P3, Auto Router,
nguon kien thuc, TTS, schema hoac quality gate cua kich ban.

## Runtime moi

1. Nhan title, message, visual cue va dung doan narration cua tung shot.
2. Mot text-model call trong scope chu artifact lap `lesson-visual-plan:v2`:
   description, composition va purpose noi bo cho moi ID.
3. Kiem du ID/coverage, kieu/do dai, notation va description trung nguyen van.
   Output budget `min(10000, max(1800, shot_count * 500))`, toi da hai muoi shot.
   Day la chan contract, khong phai semantic/human image verification.
4. `lesson-editorial:v1` quy dinh chat lieu, contour, anh sang, phan cap thi giac,
   mau theo vai tro va cach the hien phu hop chu de. Prompt tranh clip-art/khoi
   hop tuy y, yeu cau doi tuong va quan he cu the, khong che so lieu/co che moi.
   Huong dan nay khong dam bao model luon lam dung.
5. Image model chi nhan description + composition + art direction; khong nhan
   nguyen narration, title hay purpose de ve chu. Purpose luu de doi chieu.
6. Plan cache xet revision + plan/art version; prompt hash dung `lesson-shot-v4`.
   Shot luu storyboard, art version, provider/model that va ket qua OCR.
7. OCR v2, retry co gioi han, chong trung hash, row-lock merge va stale-script
   fence giu nguyen. Fail OCR khong thanh cong gia va khong upload anh bi loai.

Lap plan moi khong tu xoa anh/video hien huu. Job moi/retry hoac tao lai shot
dung prompt moi. Chi khi ghi shot moi thanh cong moi invalidates MP4 nhu cu.
Video da xuat van giu hinh cu cho den khi tao lai anh va export lai.
Khong dua chu/cong thuc vao raster AI de danh doi do ro voi lettering meo.

## Bang chung

- Live probe dau `20261021_lesson_art_direction/` bi MissingGreenlet trong setup
  user scope sau rollback; chua tao anh. Da sua probe refresh user truoc scope.
- `20261021_lesson_art_direction_v2/`: ba anh that khac hash, CloudCode
  `gemini-3.1-flash-image`; planner `gemini-3.8-flash-high`. Ca ba qua OCR v2,
  khong co tu/notation bi phat hien; cleanup uploads khong loi.
- Da xem contact sheet va anh giua o kich thuoc day du: hinh co vat lieu/anh
  sang ro hon ban cu. Day la nhan xet truc tiep, khong phai diem tham my/doc lap.
  Hinh may moc minh hoa du lieu la an du, khong duoc trinh bay nhu thiet bi that.
- Regression dau `20261021_visual_direction_contracts.xml`: ba failure (mot
  assertion tim chu `purpose` trung vao `purposeful`, hai timeout OCR o fixture
  concurrency). Giu bang chung that bai; khong doi gate production de cho pass.
- Sau sua fixture/assertion, nhom tap trung `20261021_visual_direction_focused.xml`:
  35 passed, 53 deselected. Luot nay truoc bo sung test cache version cuoi.

Kiem thu cuoi trong Docker:

| Nhom | Ket qua | Evidence |
| --- | --- | --- |
| Storyboard, OCR, concurrency, render/export, audio, recovery | 167 passed, 1 skipped | `20261021_visual_direction_media_final.xml` |
| Study quality, flashcard response, evaluation provenance, CloudCode aspect ratio | 133 passed | `20261021_visual_direction_adjacent.xml` |
| Ruff pham vi bon file Python | Pass tren host; container khong cai Ruff | Lenh Ruff theo scope ben duoi |
| Flow 09 | PlantUML checkonly + SVG pass | `20261021_visual_direction_uml/study_tasks_full_flow.svg` |

Hai nhom pytest khong trung file, tong 300 passed va 1 skipped. Skip la live
podcast opt-in (`FULL55_LIVE_AUDIO_EXPORT`), khong phai thieu FFmpeg.
Test FFmpeg MP4 du dai da chay voi anh/audio fixture; khong goi do la video AI
moi. Day khong phai luot toan backend, UI, Chat hay P3 sau thay doi nay.

Live code cuoi `20261021_lesson_art_direction_final/` tao du ba anh khac hash:
planner CloudCode `gemini-3.8-flash-high`, anh Cloudflare
`@cf/black-forest-labs/flux-2-klein-4b`. Moi anh OCR v2 pass, khong phat hien
tu/notation; cleanup khong loi. Da xem contact sheet cuoi. Source SHA256 visual
service trong evidence khop file da test:
`c6c997e29e26fea18d129efb7fc6b3396e49caf618b6d3ff115f3423ddef2a37`.
Anh dau la an du storage/RAM, anh giua minh hoa mini-batch, anh cuoi pipeline;
khong duoc coi cac may moc an du la hinh ky thuat chinh xac cua thiet bi that.
Khong dung ket qua MP4 cu de tuyen bo da export video moi theo art direction nay.

Lenh kiem scope (tu thu muc goc repo):

```powershell
docker compose exec -T backend pytest -q tests/test_study_lesson_video.py tests/test_study_visual_concurrency.py tests/test_study_audio_export.py tests/test_study_export_recovery.py tests/test_study_artifact_render_contract.py --junitxml=evaluation/results/20261021_visual_direction_media_final.xml
docker compose exec -T backend pytest -q tests/test_study_quality_service.py tests/test_study_flashcard_response.py tests/test_study_evaluation_provenance.py tests/test_cloudcode_image_aspect_ratio.py --junitxml=evaluation/results/20261021_visual_direction_adjacent.xml
ruff check server/app/services/study/study_visual_service.py server/tests/test_study_lesson_video.py server/tests/test_study_visual_concurrency.py server/evaluation/lesson_art_direction_probe.py
```

Evidence local nam trong `server/evaluation/results/` (Git ignored). Probe dung
artifact goc `c8308edd-2520-42b4-a4ac-f4359b11c6ad` chi de doc kich ban; tao ba
shot transient tu canh dau/giua/cuoi, moi canh mot shot, khong ghi row san pham.
Day khong phai luot production 15-20 shot, khong tao MP4 va khong danh gia
chuyen gia/do chinh xac tung quan he trong hinh. Ket qua kiem thoi luong MP4
truoc do nam trong [bao cao sua video](./LESSON_VIDEO_FIX_2026_10_21.md).

## Tai lieu va gioi han

Da doi chieu AGENTS, inventory, API, Auto architecture (chi buoc planning),
manual tests, Flow 09, evaluation guide va bao cao tuan. Khong doi endpoint/SSE,
ERD hay deployment dependency. Khong doi lich su experiment thanh ket qua moi.
Da restart backend va celery-worker-study sau khi kiem khong co task active;
ca hai container healthy, `GET /api/health` tra HTTP 200. Khong rebuild image
hoac thay khoa/tai khoan provider. Video goc khong bi thay boi probe.
Can xem lai video day du sau regeneration va doi chieu tung hinh voi loi dan
truoc khi ket luan ve chat luong giao duc; khong tuyen bo 100% dep/dung.
