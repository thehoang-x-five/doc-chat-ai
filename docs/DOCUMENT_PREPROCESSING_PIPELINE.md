# Document preprocessing pipeline

## Current flow

Source clarification (26/10/2026): graph enrichment for explicit document IDs
uses the SDK journaled custom-chunk insertion with the configured chunker and
document-scoped IDs, not text modification to evade deduplication. Canonical
provenance is checked before publication. Two sources with identical text must
keep separate document identities and deletion boundaries. The persistent graph
publication fence and read/write advisory locks remain necessary; SDK insertion
alone is not an atomic cross-store transaction. See `enrichment.py`, the
`services/core/rag/` integration and the dated acceptance campaign.

```text
Source
  -> parser routing (direct text/media/PaddleOCR mobile/PPStructureV3/Docling)
  -> parser-native pages and layout blocks
  -> DocumentCleaner
  -> canonical content schema v2
  -> page/block quality gate
  -> structure-aware chunking
  -> canonical text embedding + pgvector chunks with provenance
  -> native image/table asset extraction and independent pgvector indexes
  -> per-version text/visual/table/temporal/graph capability state
  -> optional Graph RAG enrichment
```

The canonical representation is the source of truth for indexing. Markdown is
only a fallback when the parser does not expose page/block structure.

Docling handles digital PDF, DOCX, PPTX and XLSX structure. Raster images
embedded in PPTX/XLSX packages are extracted from their Office media entries,
recognized with the same Vietnamese-aware OCR path and retained as image
caption blocks. Their bytes are persisted to shared storage and object storage;
archive-only paths such as `xl/media/image1.png` never cross the OCR worker
boundary. Spreadsheet table bodies also enter the textual Graph RAG stream
while their typed table assets receive an independent table embedding. Image
assets receive a native CLIP embedding from the original pixels; they are no
longer retrieved only through OCR or captions.

Digital PDF image extraction uses the union of semantic Docling picture blocks
and PDF-native raster placements reported by PyMuPDF. Docling bottom-left
coordinates are converted to normalized top-left coordinates before cropping.
Each image is persisted both in the shared asset cache and object storage, and
keeps its page, bounding box, caption, OCR text and parser provenance. The
enrichment worker rehydrates object-backed assets before vision processing, so
images remain available when OCR and enrichment run on different workers.

Standalone images use the requested Tesseract language model. In `auto` mode,
the first pass uses Vietnamese plus English; Vietnamese text is then rerun with
the dedicated `vie` model and that decision is reused for later PDF pages. This
prevents the English dictionary from winning over valid Vietnamese tone marks.
PP-OCRv5 mobile remains the
runtime fallback when Tesseract cannot read an image; its orientation/unwarping
and MKL-DNN features are disabled for CPU stability. Scanned PDFs are rendered
page-by-page at 300 DPI and recognized with the same Vietnamese-aware engine by
default, after grayscale conversion and contrast normalization for low-contrast scans.
Every rendered page is also retained as a multimodal asset, while recurring
CamScanner/BeamScanner watermark lines are removed from indexed text. This
avoids downloading the full table/formula model suite before the first
document can run. Set `SCANNED_PDF_OCR_MODE=structure` when PPStructureV3
  layout/table/formula extraction is required and its models are pre-warmed;
  the Docker image installs the matching `paddlex[ocr]` runtime extras. Uploaded
audio first tries the authenticated user's Groq STT key and falls back to
the process-cached local `faster-whisper` model when no valid key is configured.
Local transcription persists progress from decoded segment timestamps so long
media jobs do not remain visually stuck at the initial parsing percentage. CPU
defaults retain the `small` model and beam size 1. Language is detected
automatically and re-evaluated across segments for mixed-language material.
The shared VAD policy uses a lower speech threshold, wider padding and longer
silence boundary so quiet or short utterances are less likely to be removed.
Duration, post-VAD speech coverage and accepted segment counts are persisted as
diagnostics with the normalized media structure.
Hugging Face and Paddle model assets use named Docker cache volumes so worker
recreation does not require downloading them again.

The Docker image pins Tesseract `tessdata_best` 4.1.0 for Vietnamese and
English with verified SHA-256 checksums. Ordinary A4 scans are not downscaled,
portrait pages use layout-aware PSM 4 by default, and mean word confidence from
TSV output is propagated into per-page quality metrics. PaddleOCR remains a
fallback because its Latin recognizer is less reliable for Vietnamese tone
marks.

OCR output has no character-count cap. For portrait scans, the engine checks
the last reliable word position in Tesseract TSV output. If coverage ends
before 78% of the page, it OCRs an overlapping lower strip (45%-90%) with
single-block segmentation. The extra text is merged only when an overlapping
line is found and its confidence remains acceptable. This recovers text after
stamps, figures, or layout boundaries without blindly appending a second OCR
result. Configure the threshold with `TESSERACT_TAIL_COVERAGE_THRESHOLD`.

The OCR worker uses one prefork process because PaddleOCR and faster-whisper
already parallelize CPU inference internally. This prevents concurrent heavy
parsers from exhausting the worker memory or slowing each other down. A Celery
soft-time-limit failure is terminal for that attempt rather than automatically
retrying while the timed-out child is still shutting down.

OCR dispatch persists the Celery task ID on the `Job` row. Operational cancel
and supersede flows can therefore revoke the actual queued/running task instead
of only changing the database status.

Presigned uploads are size-verified and SHA-256 hashed during confirmation.
Exact content already present in the same workspace returns `409 Conflict`,
removes the new placeholder/object and does not enqueue a duplicate OCR job.
The frontend presents this as an already-existing study material instead of
displaying the raw JSON error body. Failed, deleted and archived documents do
not block a clean retry.

The upload-control-plane regression matrix covers all 28 configured extensions
through create, confirm, checksum, queue dispatch and response serialization on
real PostgreSQL. Version capability relationships are eager-loaded before
Pydantic serialization, preventing async lazy I/O (`MissingGreenlet`) after the
confirmation commit. Extraction tests then cover direct-text formats, every
image extension, PDF/Office behavior, audio routing and the read-only policy for
legacy video records.
This is distinct from a live codec/provider benchmark: claiming end-to-end
quality for every media codec still requires representative files and enabled
ASR/OCR providers in the evaluation environment.

Standalone image uploads keep two canonical representations: Vietnamese-aware
OCR text for lexical/semantic retrieval and an image block that points to the
original MinIO object for CLIP retrieval and bounded vision hydration. Parser
figure captions that have no image bytes remain text evidence and do not create
permanently failed native visual rows.

Native asset reconciliation removes rows that no longer occur in canonical
structured output, including failed rows left by an older retry or parser shape.
Canonical image/equation consumers also treat nullable parser caption, footnote,
OCR and formula fields as empty text; a valid binary image still receives a
citation anchor instead of failing XLSX/PPTX indexing on `None.strip()`.
After structure-aware splitting, a final model-tokenizer gate re-splits every
remaining oversized text, image, table or equation chunk while preserving its
locator and provenance. No chunk is published above the embedding input budget.

INDEX and ENRICHMENT may execute in parallel. OCR initializes the Graph
capability before dispatch, ENRICHMENT can advance it to `ready`, and INDEX uses
an insert-only pending initialization plus a conditional document update. INDEX
therefore cannot downgrade `graph=ready` or `READY_ENRICHED`; it also reconciles
the durable `structured.json` Graph marker when ENRICHMENT finishes first.

Graph enrichment uses a dedicated background model and controlled fallback
chain. Empty responses and provider control messages such as model-retirement
notices are treated as failures rather than knowledge extraction output. On
startup, the workspace LightRAG cache removes only entries containing those
known-invalid responses; valid cached extraction results remain intact. With
strict Neo4j enabled, a failed enrichment leaves the document at `READY_BASIC`
and retries the graph job instead of reporting `READY_ENRICHED`. Redis task
visibility exceeds the hard task limit, and a per-job execution lock plus
terminal-state guard prevents long enrichment jobs from being delivered twice.

Index publication is fail-closed. A version cannot become searchable when
chunking produces zero chunks or when the embedding service returns a vector
count different from the chunk count. Chunk rows, the active document version,
the document readiness state and the terminal index-job state are committed in
one transaction.

Native modality publication is independently degradable. Text publication
remains fail-closed, while an unavailable image/table asset records that
capability as `degraded` or `failed` without discarding valid text evidence.
`document_index_capabilities` exposes `text`, `visual`, `table`, `temporal` and
`graph` readiness for each document version. Reindex is idempotent: stable asset
keys and IDs prevent duplicate visual/table rows, and an existing text index can
be backfilled without replacing its chunk IDs.

Graph enrichment first builds and validates a job-scoped document inside an
isolated staging workspace. Only a verified result is inserted into the active
workspace while holding the workspace graph publish lock also used by readers.
The prior active graph remains available until replacement succeeds; a partial
active insert is deleted before the lock is released, and the prior graph is
retired only after the new graph metadata is durable.

For databases created before checksum persistence, run:

```bash
python scripts/admin/backfill_document_checksums.py --apply
```

## Canonical block contract

Every block carries the fields relevant to its source:

| Field | Purpose |
| --- | --- |
| `block_id` | Stable content/provenance identifier within one normalized output |
| `type` / `block_type` | text, heading, list, table, equation, image, code or transcript |
| `page_idx` | Zero-based parser page index |
| `bbox` | Parser bounding box when available |
| `section_path` | Full heading hierarchy |
| `timestamp_start/end` | Audio/video citation range |
| `parser` / `source_format` | Extraction provenance |
| `quality` | Block-level text quality metrics |
| `provenance[]` | Every page/layout/timestamp occurrence merged by exact deduplication |

Source correction 01/11: transcript MM:SS/HH:MM:SS components must be valid
(seconds/minutes below 60), and starts must be nondecreasing. The cleaner raises
an explicit error before publishing reversed segments; it never sorts or invents
times to repair the source. Equal starts are allowed; the final segment end can
remain unknown. This source contract does not certify ASR accuracy or deployment
of the corrected module into the immutable worker image.
| `source_metadata` | Schema version and document/version identity |

`DocumentVersion.parse_method` records the concrete engine used (`direct`,
`pp_ocrv5_mobile`, `pp_structurev3`, `groq-whisper` or `faster-whisper`), not
the requested `auto` routing value.

## Cleaning policy

`DocumentCleaner` performs Unicode NFC normalization, removes control,
zero-width and bidi-control characters, conditionally repairs mojibake,
removes repeated outermost headers/footers and page numbers, conditionally
dehyphenates PDF line wraps, preserves Markdown lists/tables/code boundaries,
rejects obvious OCR noise and serialized parser model artifacts, and
deduplicates exact blocks. Docling page text is exported through
`export_to_text(page_no=...)`; layout is read through `iterate_items()` and its
page provenance. Pydantic `body`, `pages`, table or picture objects are never
converted with `str()` into indexable text. Page-number removal is
limited to repeated page margins or explicit page-number/header/footer blocks;
numeric equations and numeric body data are preserved. Fenced and typed code
retain indentation and internal whitespace.

Cleaning is non-generative: it does not rewrite facts, fix spelling with an
LLM or infer missing text. Raw files remain in object storage and normalized
outputs are versioned with `schema_version=2.0`.

When parser layout covers only part of a page, normalization reconciles the
parser-native blocks with page text. It removes text already represented by
layout blocks, adds only the missing fragments, and assigns explicit reading
order so fallback text cannot move ahead of headings, tables or figures.

## Quality gates

Quality is evaluated at document, page and block levels:

- minimum usable textual/caption content for every document, including
  multimodal documents;
- page coverage for every multi-page document, with no multimodal bypass;
- Unicode replacement/mojibake and alphanumeric ratios;
- parser confidence when supplied by OCR;
- serialized Docling/Pydantic model leakage such as `RefItem(cref=...)`;
- removed-noise ratio and duplicate count.

Warnings are persisted in `normalize_stats`. Hard failures stop indexing
when most content is unreadable or fewer than half of a multi-page document's
pages contain usable text.

## Chunking policy

- Text-like blocks use LlamaIndex `SentenceSplitter`.
- Token counts and limits use the tokenizer attached to the active embedding
  model.
- Requested chunk size is clamped to the embedding model's
  `max_seq_length` so embeddings never silently truncate chunk tails.
- Long Markdown tables split by row and repeat their header in every chunk.
- Image captions are indexed as typed image chunks.
- Every object-backed image receives a canonical parent chunk, including images
  without readable text. This keeps `Citation.chunk_id` valid while the image
  itself has a separate stable `MultimodalAsset.id`.
- Original image pixels are embedded with `clip-ViT-B-32`; its normalized native
  vector is zero-padded to the separate 768-dimensional multimodal storage
  column, preserving cosine similarity without mixing it with text rows.
- Typed tables are embedded into the separate multimodal asset table and retain
  sheet/cell/page locators. Their text representation remains available to the
  canonical text and Graph RAG paths.
- Vision enrichment sends each persisted image as an `image_url` data payload.
  Attached images are classified as analysis before prompt keywords are
  evaluated, so instructions such as "generate an image description" cannot
  be mistaken for image generation.
- Image/table parser blocks that only contain a caption or extracted text stay
  searchable in the Graph RAG text pass and are not sent to the vision
  processor. Visual enrichment only receives blocks with a local image path.
- A failed vision provider call for a real image leaves multimodal enrichment
  incomplete and retryable. The pipeline never stores an error message or
  input metadata as a successful image description.
- Adjacent small OCR blocks in the same page and section are coalesced before
  sentence splitting.
- Exact duplicate chunks are embedded once while `provenance[]` retains every
  page, bounding box, section and timestamp occurrence.
- `page_start/page_end` are derived from all entries in `provenance[]`, even
  when deduplication happened during cleaning before chunking.
- Page, bounding box, section path, timestamp, parser, block ID and document
  identity are copied to each `Chunk` row.
- Vector, PostgreSQL full-text, Graph/RRF and chat citation contracts preserve `page_end` and
  `provenance[]`; the source viewer can show every cited occurrence.
- Retrieval derives page ranges from persisted `provenance[]`, so schema-v2
  chunks with stale range columns are corrected at read time without backfill.

Native retrieval merges vector, GIN-backed PostgreSQL full-text, graph, visual
and table channels with weighted RRF. The legacy `bm25` channel name remains in
the internal score contract, but production retrieval no longer loads and
tokenizes every workspace chunk in Python. The pure-Python BM25 implementation
is only a fail-soft fallback for isolated tests or a database that has not yet
applied `chunk_fts_index_v1`. Results deduplicate by artifact identity before falling back to
the parent chunk identity, preserving distinct figures on the same page. Each
native artifact inherits the vector, BM25 and graph RRF signals of its parent
chunk, and the duplicate parent-only result is removed when native evidence
replaces it. This lets relevant figures and tables enter the final `top_k`
without duplicating the same textual anchor. For a complex Agent request,
selected visual assets are rehydrated from object storage and passed to the
vision-capable drafting call under image-count and byte budgets; raw bytes and
base64 are never stored in AgentRun provenance. The current Evidence Agent sends
neutral prompts to semantic vector/FTS; explicit visual/table/multimodal intent
selects the corresponding native channels. Native indexes being available does
not mean every query searches them. Capability-aware native discovery for neutral
prompts is planned in W03/A02, not implemented by this documentation correction.
Uploaded audio and YouTube sources remain transcript evidence with timestamp
locators. Legacy video records remain viewable but cannot be reprocessed. Native
waveform or continuous-video embedding is not implemented.

## Additional product requirements

The following are the next quality controls beyond the implemented baseline:

1. Maintain a golden ingestion corpus with real digital PDFs, scanned PDFs,
   DOCX/PPTX/XLSX, images, web pages and media, including citation assertions.
2. Version cleaner/parser configuration and support targeted reprocessing
   rather than silently mixing old and new chunk schemas.
3. Add language-aware sentence segmentation for Vietnamese abbreviations,
   source code and mathematical notation.
4. Normalize table cell spans, captions, footnotes, formulas and cross-page
   tables without flattening their semantics.
5. Detect near-duplicate paragraphs across document versions, not only exact
   duplicates within one version.
6. Keep production ClamAV in required mode and add extracted-text PII/content
   policy scanning before indexed text becomes retrievable. Upload validation
   already checks magic bytes, archive structure/ratio, macros and embedded
   executables before parser dispatch.
7. Track per-parser quality, latency, fallback rate, chunk-size distribution
   and citation accuracy in observability dashboards.
8. Tune chunk size together with retrieval top-k, reranker and context budget
   using measured answer faithfulness rather than a fixed global value.

Existing documents created before schema v2 need OCR/reprocessing to recover
page/layout provenance; a plain re-index cannot recreate metadata that was
discarded by the older normalizer. Use `POST /api/v1/documents/{id}/reindex`;
the service creates a new version, commits the OCR job and dispatches it only
after the rows are visible to Celery.

## Runtime verification

The repaired production-format samples have been exercised through the full
Docker pipeline:

| Format | Concrete parser | Result |
| --- | --- | --- |
| PDF | Docling | 29 pages, 127 chunks, `READY_ENRICHED` |
| Scanned PDF | Tesseract Best auto -> `vie` + page vision | 4 pages, 8,316 normalized characters, 25 text chunks and 4 persisted image chunks; per-page OCR confidence 91.13%-93.10% |
| PNG | Tesseract Best language-aware | Vietnamese tone marks preserved, 2 chunks, `READY_ENRICHED` |
| XLSX | Docling + table-aware Graph RAG | 3 sheets, 31 table blocks, 156 chunks, `READY_ENRICHED` |
| PPTX | Docling | Synthetic Vietnamese slide extracted with correct Unicode |
| M4A | faster-whisper | 378 chunks, 55 graph entities, 75 relations, `READY_ENRICHED` |
| DOCX | Docling | Existing active samples contain chunks and are `READY_ENRICHED` |

Direct-text contract tests exercise UTF-8/UTF-16 TXT, Markdown, CSV, JSON,
RTF Unicode escapes, ODT XML, HTML and XHTML visible-text extraction. Every
configured image extension is checked against the lightweight OCR route, and
Office package tests cover embedded raster media in PPTX/XLSX. These checks
complement PDF bottom-left coordinate, native-region fallback, object-storage
rehydration and crop tests, but do not replace a versioned real-world golden
ingestion corpus.
