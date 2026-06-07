# Manual Chat Test Plan - TheDocAI

Ngay tao: 2026-06-04
Pham vi: page Chat, 3 chat modes, image upload, image generation, RAG citations, edit/regenerate, metadata SSE.

## 1. Chuan bi truoc khi test

- Backend, frontend, postgres, redis, neo4j, minio dang chay.
- Workspace co it nhat 2 tai lieu da index `READY` hoac `READY_ENRICHED`.
- Co 1 tai lieu noi dung ro ve NLP/Transformer de test RAG.
- Co 1 anh hop le `png/jpg/webp` de upload o thanh chat.
- Co it nhat 1 model text va 1 model vision kha dung.
- Mo DevTools Network de quan sat SSE `/api/v1/chat/stream`.

## 2. Nguyen tac pass/fail chung

- Chat chinh chi goi `/api/v1/chat/stream`, khong goi `/api/v1/chat/direct`.
- Moi assistant response phai co `saved` event va sau refresh van con dung message.
- Metadata duoi bong bong khong bi nhay model noi bo thanh model khac.
- Citation chi hien khi co source du ngưong, khong hien cac source `1%`/qua thap.
- RAG-only khong duoc tu tra loi factual neu khong co tai lieu noi bo phu hop.
- LLM-only khong co citations, khong dung document tools/RAG.
- Image generation chi chay khi bat `image_generation_mode` tu nut `+`.

## 3. Matrix test che do thuong, image_generation_mode = false

| Input | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Text chao hoi | Khong bypass thanh direct neu policy yeu cau docs; neu khong can docs co the tra loi ngan khong citation | Direct chao hoi, khong citation | Direct AI, khong citation |
| Cau hoi ve tai lieu | Bat buoc lay docs, co citations >= ngưong | Lay docs + AI, co citations neu docs phu hop | Tra loi AI thuan, khong citations |
| Cau hoi ngoai tai lieu | Tu choi/bao khong tim thay trong docs | Co the tra loi bang AI, citations chi neu co docs phu hop | Tra loi AI thuan |
| Text + anh: hoi anh nay la gi | Vision doc anh; citations chi khi hoi ve docs | Vision doc anh; co the ket hop docs neu prompt can | Vision doc anh, khong docs/citations |
| Chi upload anh | Mo ta anh bang vision hoac hoi them prompt | Mo ta anh bang vision hoac hoi them prompt | Mo ta anh bang vision hoac hoi them prompt |
| Prompt tao anh | Bao can bat che do tao anh | Goi y bat che do tao anh, khong tao anh | Goi y bat che do tao anh, khong tao anh |
| Prompt tao anh + anh reference | Bao can bat che do tao anh / RAG-only khong tao anh | Goi y bat che do tao anh | Goi y bat che do tao anh |
| document_ids = [] | Tra loi khong co tai lieu nao, khong vao LLM fallback | Normalize thanh None hoac tiep tuc theo Hybrid | Normalize thanh None, LLM-only tiep tuc |

## 4. Matrix test che do tao anh, image_generation_mode = true

| Input | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Prompt tao anh | Chan va bao RAG-only khong tao anh | Tao anh bang ImageGenerationService | Tao anh thuan, khong RAG/tool/citations |
| Prompt tao anh theo tai lieu | Chan va bao RAG-only khong tao anh | Retrieve docs de enrich prompt, sau do tao anh | Tao anh thuan, khong docs |
| Prompt tao anh + anh reference | Chan va bao RAG-only khong tao anh | Vision doc anh reference, co the them docs neu prompt can, sau do tao anh | Vision doc anh reference, tao anh thuan |
| Chi upload anh | Hoi them prompt tao anh hoac bao can mo ta yeu cau | Hoi them prompt tao anh | Hoi them prompt tao anh |
| Text thuong khong lien quan tao anh | Chan/hoi lai vi dang mode tao anh neu can | Khong nen tao anh neu intent khong phai tao anh | Khong nen tao anh neu intent khong phai tao anh |

## 5. Test citation va do lien quan

### 5.1 RAG-only co source tot

1. Chon RAG-only.
2. Chon tai lieu NLP/Transformer.
3. Hoi: `Tai lieu nay noi gi ve Transformer?`
4. Ky vong:
   - Co inline citation gan dung sau cau/paragraph lien quan.
   - Popover citation hien title, page, quote, do lien quan.
   - Do lien quan khong con toan `1%`.
   - Neu citation duoc hien thi thi score >= 30%.
   - Metadata cuoi message co `Citations: n`.

### 5.2 RAG-only khong co source

1. Chon RAG-only.
2. Hoi cau khong co trong tai lieu: `Tai lieu nay noi gi ve lich su bong da Brazil?`
3. Ky vong:
   - Khong fabricate.
   - Tra loi khong tim thay thong tin lien quan trong tai lieu noi bo.
   - Khong hien citation 1%.

### 5.3 Hybrid source thap

1. Chon Hybrid.
2. Hoi cau ngoai tai lieu.
3. Ky vong:
   - Hybrid co the tra loi bang AI.
   - Khong gan citation neu source retrieval duoi ngưong.
   - Khong hien popover source 1%.

### 5.4 Citation sau refresh

1. Gui cau hoi RAG co citation.
2. Refresh browser.
3. Mo lai conversation.
4. Ky vong:
   - Citation van dung thu tu.
   - Popover van mo duoc.
   - Do lien quan van dung, khong mat thanh 1% do refetch DB/SSE mapping.

## 6. Test edit/regenerate

1. Gui message user: `chao`.
2. Bam sua message do thanh: `Tom tat tai lieu NLP nay`.
3. Chon RAG-only hoac Hybrid roi luu.
4. Ky vong:
   - User bubble cu duoc update in-place.
   - Khong tao them user bubble trung lap.
   - Cac assistant message sau user target bi xoa va sinh lai.
   - SSE co `saved` va sau refresh van dung.

## 7. Test continuity LLM-only

1. Chon LLM-only.
2. Hoi: `Ten toi la An, hay nho trong cuoc hoi thoai nay.`
3. Hoi tiep: `Toi ten gi?`
4. Ky vong:
   - Tra loi dung theo history/rolling summary.
   - Khong co citations.
   - Network/log khong co document retrieval/tool calls.

## 8. Test tool/document metadata

1. Chon RAG-only.
2. Hoi: `Workspace nay co bao nhieu tai lieu?`
3. Ky vong:
   - Internal document tool co the short-circuit.
   - Khong can citation noi dung neu chi la metadata DB.
   - Metadata co tool_calls neu backend tra ve.

4. Chon LLM-only.
5. Hoi cung cau tren.
6. Ky vong:
   - Khong goi tool tai lieu.
   - Tra loi theo AI thuan hoac bao khong truy cap tai lieu trong mode nay.

## 9. Test cache/dedup

1. Gui cung mot cau hoi RAG trong cung conversation.
2. Ky vong neu cache hit:
   - Van emit token/metadata/saved binh thuong.
   - Citation restore khong crash FK.
   - Khong co citation chunk_id zero UUID.
   - Metadata co cache hit neu UI dang hien.

## 10. Test upload anh sai dinh dang

1. Bam upload anh o thanh chat.
2. Chon file khong phai anh, vi du `.txt`.
3. Ky vong:
   - Hien toast loi.
   - Khong alert browser.
   - Khong goi stream.

## 11. Log can quan sat khi fail

- Backend logs:
  - `Reranker`
  - `citations`
  - `retrieval_fallback`
  - `RAG-only`
  - `FunctionCallingService`
  - `image_generation_mode`

- Network SSE events:
  - `progress`
  - `token`
  - `citations`
  - `metadata`
  - `saved`
  - `done`
  - `error`

## 12. Checklist ket luan

- [ ] RAG-only source tot co citation >= 30%.
- [ ] RAG-only source kem khong hien citation 1%.
- [ ] Hybrid khong gan source kem vao tham khao.
- [ ] LLM-only khong dung RAG/tool/citations nhung van giu mach hoi thoai.
- [ ] Image upload duoc vision doc, khong OCR o chat.
- [ ] Image generation chi chay khi bat mode tao anh.
- [ ] Edit khong tao duplicate user bubble.
- [ ] Refresh conversation khong mat citations/metadata.
- [ ] SSE co saved/done day du.
- [ ] Khong con request `/api/v1/chat/direct`.
