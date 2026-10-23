# Sua video bai hoc - 21/10/2026

## Pham vi

Day la snapshot sua loi ky thuat truoc nang cap tham my. Storyboard v2 va art
direction v1, cung pham vi kiem anh moi, duoc ghi rieng tai
[Nang chat luong hinh video](./LESSON_VISUAL_DIRECTION_2026_10_21.md).
MP4 280,084 giay ben duoi khong phai video tao lai bang phong cach moi.

Sua hai loi tai hien duoc: anh AI co chu/cong thuc bien dang va MP4 duoi
nguong 240 giay. Khong bo quality gate, khong chen khoang lang, khong thay
anh AI bang the chu de danh dau thanh cong.

Run goc: `762020d8-5ac4-4384-86a0-76323d78d4b0`.
Artifact checkpoint: `c8308edd-2520-42b4-a4ac-f4359b11c6ad`.
Luot retry tai su dung kich ban/checkpoint da co, khong phai luot generation
kich ban moi. Ket qua cu 239,547 giay van la bang chung that bai lich su.

## Thay doi runtime

- Lap mot batch visual plan bang model text trong scope cua chu artifact.
  Moi shot co mo ta doi tuong/quan he nhin thay duoc, bam narration; khong gui
  nguyen loi dan, tieu de, code hay cong thuc vao model tao anh.
- Plan kiem du coverage, ID duy nhat, do dai va ky hieu; luu theo script revision.
  Khi script thay doi trong luc planning/generation, ket qua stale khong duoc ghi.
- `lesson-image-text:v2` chan lettering day dac, tu ro co confidence cao va
  token so/cong thuc nhan dien duoc. OCR khong kha dung thi fail closed.
  Retry anh mot lan; anh bi loai khong duoc upload. Day khong phai kiem chung
  noi dung khoa hoc hay bao dam OCR phat hien moi dang chu bien dang.
- Phan biet loi quota, anh khong qua quality gate va loi provider.
- Pace tong narration theo tong thoi luong kich ban trong khoang toc do
  `0.8..1.2`. Target noi bo nam trong `241..359` giay de tranh bien codec.
- Test encoder that phat hien `-shortest` van de video mot segment dai hon
  audio khoang 1,1 giay. Moi segment nay co `-t` tu audio do duoc.
- Sau concat, ffprobe kiem H.264/AAC, 1280x720, dong bo hinh/tieng va ca ba
  duration (container/video/audio). Moi duration phai trong `240..360` giay,
  gan target trong 0,5 giay. Chi sua drift codec toi da 2%, mot lan, roi do lai.
- `lesson-mp4:v2` duoc ghi vao manifest export. Cache policy cu khong duoc
  bao download-ready; download tra 409, POST export se xep render moi.
- Loi contract media la terminal va hien ly do can sua, khong goi TTS lai
  nhieu lan cho cung mot kich ban/bo anh khong hop le.

## Kiem thu

- Ruff trong pham vi thay doi: dat.
- Study/quality/render/export contracts: 133 passed, 3 deselected
  (`20261021_lesson_study_contracts.xml`); khong la live generation.
- Regression media/anh/concurrency/audio/export: 127 passed, 1 skipped
  (`20261021_lesson_media_regression_v2.xml`). Skip la podcast live opt-in,
  khong phai thieu FFmpeg. Hai test encoder MP4 du dai chay that trong Docker;
  anh va tieng cua chung la fixture, khong thay cho kiem provider/TTS that.
- Luot dau `20261021_lesson_media_regression.xml` giu nguyen hai failure:
  assertion phan biet hoa/thuong cua fixture va loi sync segment that.
- Toan backend tai moc dau: 1278 passed, 1 skipped, mot warning FAISS/NumPy
  (`20261021_lesson_full_backend.xml`). Day la moc truoc bo sung cac negative
  test cuoi; luot final duoc luu rieng, khong cong cac bo test giao nhau.
- Contract delta cuoi: 85 passed, 3 deselected
  (`20261021_lesson_contracts_final.xml`).
- Toan backend final: **1285 passed, 1 skipped**, khong failure/error,
  612,39 giay (`20261021_lesson_full_backend_final.xml`). Skip la podcast
  live opt-in; FFmpeg va hai test MP4 du dai chay that, khong skip.
- Flow 09 da qua PlantUML checkonly va render SVG trong
  `20261021_lesson_uml/`; khong thay doi cac flow khac.

## Live

Retry API -> Celery da hoan thanh 15/15 anh khac nhau, tung anh qua policy v2.
Planner scoped chon `claude-sonnet-4-6`. CloudCode image van het quota; Auto
fallback sang Cloudflare FLUX.2 Klein tao du anh. Da xem contact sheet va ba anh
dau o kich thuoc day du; khong dung OCR pass de suy ra dung khoa hoc.
Export qua API -> Celery -> Edge TTS -> FFmpeg -> download da hoan tat:

| Kiem tra | Ket qua |
| --- | --- |
| Job retry | DONE, attempt 2, giu artifact checkpoint goc |
| Anh | 15/15 khac hash, dung byte hash, policy v2 pass; Cloudflare FLUX.2 Klein |
| Container MP4 | 280,084 giay; 3.693.534 bytes |
| Hinh | H.264, 1280x720, 280,083333 giay |
| Tieng | AAC, 280,008 giay; mean volume -18,2 dB |
| Dong bo | Chenh duration hinh/tieng khoang 0,075333 giay |
| File tai xuong | HTTP 200, decode toan bo bang FFmpeg khong loi |
| Sau restart | Health 200; API bao completed/download_ready; download 200 va SHA256 khop ban da kiem (`post_restart.json`) |
| Frame | Ba frame mau khong trong va thay doi; da xem truc tiep |
| Ket luan gate ky thuat ca nay | Dat 240-360 giay, co hinh/tieng va anh qua chot moi |
| Thoi gian worker | Retry anh/checkpoint khoang 705,87 giay; export TTS/encode khoang 414,08 giay |

SHA256 MP4: `89e4fc539021020abc1bd5d8e77ce951b88dc1658fdb0cd158b70780818f789c`.
Thoi luong theo kich ban goc 280 giay, khong phai dung 300 giay. Day la video
khoang nam phut theo contract 240-360 giay; khong duoc bao thanh 5:00 chinh xac.
Khong thay doi kich ban/nguon de lam gia thoi luong. Khong co danh gia chuyen gia
cho moi hinh minh hoa, khong suy ra cac chuong trinh tao anh khac se luon qua chot.
Ca nay da dat gate chuc nang nhung van cham: thoi gian tao anh va tong hop
giong doc phu thuoc provider; khong tuyen bo da dat SLO latency production.
Evidence cuc bo, khong chua token/key: `server/evaluation/results/20261021_lesson_video_repair/`.

## Tai lieu dong bo

Inventory, AGENTS, API reference, manual test plan va Flow 09 duoc cap nhat.
Khong doi schema, dependency, Chat/Agent flow hay model Auto cua cac mien khac.
Khong dung ket qua nay de ket luan toan bo san pham hoac chat luong nghien cuu dat 100%.
