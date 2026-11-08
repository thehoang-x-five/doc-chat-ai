# TUẦN 8 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ trong việc ra quyết định và phân tích dữ liệu đa phương thức  
**Ngày cập nhật:** 05/10/2026

## 1. Góp ý của giảng viên

Tuần này nhóm chưa nhận góp ý mới. Nhóm tiếp tục yêu cầu chuyển sang thực nghiệm và đối sánh các phương pháp trên cùng điều kiện.

## 2. Công việc đã thực hiện

- Đã xử lý **10 tài liệu mới** gồm văn bản, bảng và ảnh. Kiểm thử hỏi đáp trên kho này đạt **6/12 ca**; sáu ca RAG thông thường không qua ngưỡng chất lượng. Phép chấm từ vựng Việt-Anh có dấu hiệu sai lệch, nhưng nhóm chưa đủ căn cứ để coi các câu trả lời đó là đúng.
- **16/16 tác vụ học tập** tạo và tải lại được kết quả, nhưng đều còn cảnh báo nội dung. Lần chạy video cũ chỉ có **2/7 hình**. Luồng mới đặt mục tiêu 15-20 hình, mặc định chọn route ảnh còn quota và giữ nguyên model khi người dùng chọn cụ thể; tác vụ văn bản ở Xưởng có fallback Auto. Các thay đổi sau lần chạy cũ mới qua test code, **chưa có video 15 hình thành công qua provider thật hoặc kiểm thử lại ma trận 55 tiêu chí**.
- Đã sửa lỗi yêu cầu chẩn đoán học tập bị chuyển nhầm thành tạo Quiz. Kiểm thử quyền truy cập đạt **15/15**, luồng Quiz/Flashcard/phê duyệt đạt **6/6**. Bộ test backend trước các sửa đổi provider mới đạt **697/697**; một lỗi phê duyệt HTTP 422 ở lần chạy trước vẫn cần theo dõi.

## 3. Đối sánh bước đầu

Ngày 05/10, nhóm **tính lại metric trên prediction dev đã lưu**, không chạy lại model hay mở tập test. Trên **70 câu MultiModalQA**, các cách truy xuất dùng cùng tập ứng viên cho từng câu:

| Cách truy xuất | Recall@5 | Hit@5 |
|---|---:|---:|
| Từ khóa BM25 | 0,668 | 0,814 |
| Vector văn bản | 0,694 | 0,886 |
| Kết hợp văn bản có trọng số | 0,663 | 0,829 |
| Kết hợp văn bản, ảnh và bảng | **0,761** | **0,943** |

So với kết hợp văn bản cùng trọng số, phương án có ảnh/bảng tăng Recall@5 trung bình **0,098**: tốt hơn ở 14 câu, kém hơn ở 9 câu và bằng ở 47 câu. Khoảng tin cậy bootstrap 95% là **[-0,002; 0,200]**, nên mẫu nhỏ này **chưa chứng minh cải thiện chắc chắn**. Nhóm câu chỉ dùng ảnh cải thiện, nhưng câu chỉ dùng văn bản và câu kết hợp bảng-văn bản lại giảm.

Trên **20 mẫu QA lấy từ train của RAGTruth**, prediction của Critic prompt v4 cho F1 **0,833**, nhưng báo nhầm 4/10 mẫu không có ảo giác. Đây không phải kết quả prompt/runtime hiện tại, cũng chưa phải so sánh end-to-end. [Sơ đồ đối sánh](WEEK_08_COMPARISON_DIAGRAM.md) ghi rõ phần đã đo và phần còn thiếu.

## 4. Kế hoạch tuần tới

Nhóm sẽ gán nhãn thủ công mệnh đề và trích dẫn của 12 ca hỏi đáp, hiệu chỉnh phép chấm song ngữ rồi chạy lại các ca đó. Sau đó nhóm khóa dữ liệu dev, model, `top-k` và ngân sách để so sánh các baseline với kiến trúc đa tác tử trên **cùng câu hỏi**. Chỉ sau khi chốt cấu hình mới mở tập test. Hiện **chưa có kết quả đối sánh chính thức** chứng minh kiến trúc đề xuất tốt hơn baseline; chất lượng quyết định học tập cũng chưa có nhãn chuyên gia.

**Bằng chứng:** `server/evaluation/results/public_dataset_pilot_native_thresholded/20260927T105349Z/multimodalqa_retrieval_predictions.jsonl`; `server/evaluation/results/public_dataset_pilot_critic_v4/20260927T094932Z/ragtruth_critic_predictions.jsonl`; `docs/reports/history/FULL_FLOW_55_TEST_MATRIX_2026_10_05.md`.

**Cập nhật sau mốc báo cáo:** [Kết quả E2E và đối sánh cục bộ ngày 06/10](../history/E2E_COMPARISON_2026_10_06.md); không gộp vào kết quả nghiên cứu chính thức của tuần 8.
### Runtime follow-up 06/10/2026: malformed CloudCode lesson image

A live five-minute lesson run created 7/15 shots, then CloudCode returned HTTP 200 with invalid image data. The worker correctly retained the generated script and completed shots, but the UI exposed a generic transformation error. The image adapter now validates base64 and the decoded PNG/JPEG/WebP before reporting success; the lesson shot path retries a malformed response once. Persistent failure surfaces the partial count and retry instruction. Focused regression: 56 passed, 1 skipped (host ffmpeg unavailable), covering invalid and valid inline image payloads, malformed-image retry, and the public partial-failure message. This is not evidence that the remaining eight live images or MP4 have completed.

### Language follow-up 07/10/2026: English video despite Vietnamese selection

The later retry did complete 15 distinct images and an MP4 for the same artifact, but inspection showed `output_language=vi` and English narration. The LLM draft and one correction failed the five-minute quality contract; `StudyTransformationService._repair_five_min_lesson()` then copied English source excerpts into seven 40-second scenes without checking the requested language. `StudyArtifactExportService` also used an `en-US` voice for every lesson. The runtime now rejects mismatched narration during validation and export, allows source-copy fallback only when source excerpts match the requested language, and selects `vi-VN-HoaiMyNeural` for Vietnamese lessons or `en-US-AvaMultilingualNeural` for English lessons. Focused Study tests: 50 passed, 1 skipped on the host (`ffmpeg` unavailable). The existing English MP4 is unchanged; no new live Vietnamese video was generated or quality-rated in this follow-up.

### Language and viewer follow-up 07/10/2026

Learning Studio now exposes a workspace-scoped Vi/En output-language choice for all 16 activities, independent of the UI locale. The existing backend request contract carries that choice into artifact generation. Five-minute lessons now reject mismatched narration and visible scene text (title, message, bullets) during validation and MP4 export; the browser preview uses the stored language for speech. Legacy scene cards no longer overlay the UI-language artifact title. MP3 podcast export also chooses vi-VN or en-US speaker voices. The lesson viewer hides the scene/shot overlay and total-count heading; its first size controls were superseded by the panel toggle described below. Focused Study tests: 55 passed, 1 skipped on host (`ffmpeg` unavailable); frontend ESLint and Vite build passed. App-wide TypeScript check still fails in existing Chat/KnowledgeBase code, outside these changes. No new live Vietnamese MP4 was generated; old exports are unchanged.

### Podcast viewer and Docker FFmpeg check 07/10/2026

The host-side MP4 test skip does not describe the Docker runtime: backend Docker has FFmpeg 5.1.9. The full focused Study suite passed in that container (56 passed, 0 skipped), including the playable-MP4 test. The podcast viewer no longer switches between Audio and Transcript tabs. Its right-side dialogue panel now shows complete turn text and retains turn selection for playback. Frontend ESLint and Vite build passed; the existing app-wide TypeScript errors remain in Chat/KnowledgeBase. No new live podcast export was generated for this UI change.

### Viewer control correction 07/10/2026

The earlier +/- controls were the wrong interaction. Both the podcast transcript and five-minute lesson scene panels now use a single PanelRight toggle in the player: collapse slides the right panel away and expands the player; reopen restores the panel. Hidden panel buttons leave the tab order. The mock-exam count inputs show compact TN/TL (MCQ/WR in English) labels with full accessible names; request fields and counts are unchanged.

### Output-language and viewer follow-up 08/10/2026

The model trigger in the AI request panel now keeps a fixed width, and the podcast turn counter sits immediately beside the right-panel toggle. The selected Vi/En output language, independent of source-document language, controls newly generated lesson narration and scene text. When both normal generation attempts fail, the five-minute structural fallback now translates seven source excerpts into the selected language through the authenticated user's text model, validates passage count, language, length and unchanged numerical evidence, then builds localized scenes. Its lexical semantic check uses the translated passages while citations still point to the original source chunks. English lesson field labels are parsed. This remains an LLM translation, not an independent cross-language factual proof. Host focused Study tests: 57 passed, 1 skipped because host FFmpeg is unavailable; no live provider translation or new MP4 has been verified in this follow-up. Older artifacts/exports are not rewritten.

Docker verification of the same focused Study suite: 58 passed, including FFmpeg video rendering. Frontend ESLint and production Vite build passed.

### Learning Studio control layout 08/10/2026

The AI instruction toolbar now places output language, task-specific depth/count controls and the fixed-width model selector inside one Configuration popover. The template-prompt command remains next to it. Selected settings and the Study request payload are unchanged. Frontend ESLint and Vite production build passed; no new Study job was created to verify the visual interaction against a live provider.

### Lesson player height 08/10/2026

The five-minute lesson player no longer stretches vertically with the adjacent scene panel. Its dark playback bar has smaller vertical padding, removing the blank area below the controls while leaving the 16:9 illustration and playback actions unchanged.

Follow-up: the scene rail had `overflow-hidden` with a child whose percentage height did not establish a scroll viewport. The rail now owns `overflow-y-auto`; a ResizeObserver matches its desktop maximum height to the measured player, while mobile uses a bounded independent scroll area. The video modal body sizes to the player where space permits and can still shrink/scroll on short screens. This removes excess empty space under the player without clipping later scenes.

### Mock exam answer formatting 08/10/2026

The Configuration popover again shows full Multiple choice and Essay labels on separate rows. A stored mock exam showed that the original Markdown contained the closing `*` in an italic explanation, while the answer parser removed it and merged the next Part II heading into the same explanation. The parser now preserves balanced emphasis and stops at Part headings. Artifact API responses reparse mock exams from their original Markdown so older results display correctly after reload without changing persisted source text. The focused Study/render response tests passed (49 tests); this is a parser and UI fix, not a new model-generation evaluation.
