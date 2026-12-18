# Experiment log

Every result in this project, and how it was produced. Newest entry first.

The way of keeping it follows "Ten Simple Rules for Reproducible Computational Research"
(Sandve et al., PLOS Computational Biology, 2013,
https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285, read 2026-12-03):
rule 1 (for every result, keep track of how it was produced), rule 3 (exact versions of external
programs), rule 4 (version control all scripts), rule 6 (note random seeds), rule 7 (store the raw data
behind every number), rule 9 (connect statements to results).

Each entry gives: the question, the script and command, the commit and inputs, the environment, what
was seen, and what was decided. Measured runs of the full pipeline also write a manifest in `runs/`.

## Environment (2026-12-03, unless an entry says otherwise)

| Part | Version |
|---|---|
| OS | Windows 10 Pro 10.0.19045 |
| Python | 3.11.9 |
| Tesseract | 5.5.0.20241111 (UB Mannheim build) |
| Tesseract models | `scripts/get_models.py` pins every file by SHA-256: `std` = tesseract-ocr/tessdata@ced7875, `best` = tesseract-ocr/tessdata_best@e12c65a |
| Browser used to render sheets | Microsoft Edge 158.0.4370.45, through Playwright 1.65.2 |
| OpenCV | opencv-contrib-python 4.10.0.84 |
| Augraphy | 8.2.6 |
| PaddlePaddle / PaddleOCR | 3.2.0 (CPU) / 3.7.0; from E12 on, paddlepaddle-gpu 3.2.2 (CUDA 12.6 build); from E13 on, PaddleOCR 3.8.0 and PaddleX 3.8.0 |
| llama.cpp (E13 on) | build b12939 (CUDA 12.4 Windows x64), serving the two PaddleOCR-VL-1.8 GGUF files |
| LiteParse (OCRia-nano-1) | 2.21.5 |
| GPU (E12 on) | NVIDIA GeForce GTX 1650 Max-Q, 4,095 MiB, Turing, compute capability 7.5, driver 610.78; CUDA 12.8 and cuDNN 9.7 from the NVIDIA toolkit |

---

## E16, 2026-12-03 14:00-14:20: a word-joining bug, found while drawing the README figure

- **Seen.** To draw where each field sits on the two requested sheets, field labels were looked up in
  PaddleOCR's text lines (`samples/fiche_ar.paddleocr.json`). The Arabic name label was not found: PaddleOCR
  returns it as two word boxes, `اسم` [1429, 382, 1480, 414] and `المؤسسة` [1317, 377, 1432, 418], and
  `merge_words` did not join them.
- **Cause, in the code.** `merge_words` met the boxes in top-to-bottom order and measured the gap in one
  direction only. `المؤسسة` sits 5 px higher, so it came first, and the gap was measured the wrong way.
  This is also why PaddleOCR's own result on that sheet took the wrong line for the name (`ش ش وذ`).
- **Changed** (`9c9ab51`): the gap and the word order come from the positions. A first version also glued
  an icon or logo read as one or two letters to a value (`O 28, Rue Mongi Slim`, `SM Société ...`): replay
  showed 3 dev and 2 real-photo fields lost. So an out-of-order pair now joins only when both words have
  3 or more characters.
- **Measured by replay** (`python -m eval.replay`) on every dev, test and real-photo run: PaddleOCR dev +2
  Arabic fields (ar_003_clean address, ar_009_clean name; sheets right 53 -> 55), 0 lost anywhere; no
  change on the test runs, which have no such pair.
- **Not proved.** The pattern is rare in this data; real scans may have more of it.

## E15, 2026-12-03 11:10-13:22: held-out test set and real photos

- **Runs** (96 test sheets never used while building; 68 real photos), all with the extractor of E14:
  routed `runs/20261203-111056_routed_test`, PaddleOCR-VL-1.8 `runs/20261203-112821_paddle-vl-1.8_test`,
  PaddleOCR `runs/20261203-122746_paddle_test` (CPU), OCRia `runs/20261203-114904_ocria_test`,
  Tesseract `runs/20261203-115726_tesseract-lines_test` and `runs/20261203-115227_tesseract-page_test`,
  Gemini `runs/20261203-131403_gemini_test`; real photos `runs/20261203-115932_paddle-vl-1.8_all`,
  `runs/20261203-125955_routed_all`, `runs/20261203-122504_paddle_all` (GPU), `runs/20261203-131149_ocria_all`.
- **Sheets with all three fields right, test set:** PaddleOCR-VL-1.8 58/96 (French 41/48, Arabic
  17/48); routed 55/96; PaddleOCR 40/96 (Arabic 3/48); OCRia 26/96; Tesseract lines 23/96, page 17/96;
  Gemini (reference) 96/96. Per field with PaddleOCR-VL-1.8: matricule 94/96, name 81/96, address 63/96.
  Its dev result with the same extractor was 86/144 (60%); test 58/96 (60%).
- **Real photos:** PaddleOCR-VL-1.8 13/68 (French 12/26, Arabic 1/42; Arabic names 17/42), routed 7/68,
  PaddleOCR 5/68, OCRia 0/68.
- **Error split on the test set** (`python -m eval.error_split`), PaddleOCR-VL-1.8: Arabic names 36 right,
  8 extraction-side, 4 reading; Arabic addresses 21 right, 11 extraction-side, 16 reading. PaddleOCR:
  Arabic names 39 and addresses 43 reading errors of 48.
- **GPU memory events, read by the spill guard** (a local watcher, not in this repository, that stops a
  run past 1,100 MiB of shared memory):
  - routed: the card peaked at 3,868 MiB with PaddleOCR's French models, the layout model and
    llama-server, no spill;
  - PaddleOCR alone on the test set, GPU: stopped twice, once beside llama-server (1,823 MiB spilled when
    its Arabic models loaded) and once alone (3,798 MiB on the card plus 1,245 MiB spilled after 21 French
    pages): Paddle keeps the memory it takes for large pages. Its test run was made on the CPU instead;
    its real-photo run (smaller images) finished on the GPU at 2,456 MiB;
  - after the overflow at 11:49, Windows had moved idle llama-server's model to system RAM (387 MiB left
    on the card); one request brought it back (2,227 MiB) at normal speed. The VL test run had ended at
    11:46.
  - The Windows page file grew from 16.1 GB to 29.6 GB over the day's memory peaks (its peak use 22.5 GB);
    a system-managed page file returns to its starting size after a restart.
- **Times are not clean timings:** runs overlapped on the CPU (OCR on the GPU, Tesseract on the CPU).
  In line mode fr_028_scan alone took 808 s. Two runs had the machine to themselves:
  PaddleOCR-VL-1.8 (10:28 to 10:46 UTC), median 15.6 s per French page and 5.7 s per Arabic page; the
  routed run (10:11 to 10:28 UTC), PaddleOCR on the GPU 2.3 s per French page, and VL-1.8 18.0 s per Arabic
  page while PaddleOCR's models shared the card. CPU timings are in E11.
- **Correction, 2026-12-18.** The line above first said ar_031_scan took over 20 minutes. The run file
  says 385 s, and its 96 page times add up to the 62 minutes of the run, so no time is missing.
- **Gemini usage:** 96 requests, 141,440 input and 10,104 output tokens, no failed request, no answer cut
  off.

## E14, 2026-12-03 10:55-11:10: extractor fixes for PaddleOCR-VL output, measured by replay

- **Question.** E13's error split put about half of VL-1.8's remaining Arabic errors, and 19 of its 24
  French address errors, after a correct reading. Which extractor rules lose them, and can they be fixed
  without breaking other engines?
- **Tools.** `python -m eval.error_split` (`3cd827f`) sorts each wrong field into extractor, assembly or
  reader error. `python -m eval.replay` (`c638386`) re-runs the extractor on the OCR lines a run saved
  and lists every field that changed; with unchanged code it reproduces the recorded scores of all five
  local dev runs exactly. Each fix below was measured on the five local dev runs (VL-1.8, PaddleOCR,
  OCRia, both Tesseract modes) and kept only with 0 fields lost.
- **Fixes and their effect** (VL-1.8 dev run, against its recorded scores; cumulative):

  | Commit | Cause found in the saved lines | VL-1.8 sheets right | Other engines |
  |---|---|---|---|
  | `08b1f34` | VL gives table cells boxes as wide as their column, so the label `Forme juridique` reached over the next row's value and claimed the address | 63 -> 77 (addresses 76 -> 90) | unchanged |
  | `3a4366a` | icons beside contact lines read as symbols at the start of a value (`☎ 99, Rue ...`, `⦿ 74 نهج ...`, `⓪`) | 77 -> 83 (addresses 90 -> 100) | Tesseract addresses: lines 44 -> 50, page 33 -> 43 |
  | `710ecfd` | a name already ending with its legal form took the next line, a section title (`معطيات أساسية`) | 83 -> 86 (names 107 -> 112) | unchanged |
  | `a1546d4` | the model wrote one name as a LaTeX formula (`$$ \text{...} $$`); fixed in the VL engine | not replayable: saved lines hold the formula | - |

- **Left as they are:** reading errors (`Monasir`, `ش.خ.1` for `ش.خ.ا`, one-dot errors), and wrong
  picks on single photos. A rule for one page would be tuning to the dev set.
- **Not proved.** The fixes were found on the dev set; the held-out test set measures them.

## E13, 2026-12-03 09:55-10:55: PaddleOCR-VL-1.8 through llama.cpp runs on the 4 GB GPU

- **Why.** PaddleOCR 3.8.0 and PaddleOCR-VL-1.8 came out on 2026-12-03 (PyPI; GitHub release v3.8.0;
  model card https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8, read 2026-12-03). The card reports
  Arabic on MDPBench rising from 76.26 (VL-1.6) to 94.20 (VL-1.8): the vendor's figure, tested here on
  our sheets. The PaddleOCR team also publishes BF16 GGUF files for llama.cpp, which does not go through
  Paddle's float32 path of E12.
- **Setup.**
  - llama.cpp build b12939 (`llama-b12939-bin-win-cuda-12.4-x64.zip`, SHA-256 `811c10c8…5417b`), from
    github.com/ggml-org/llama.cpp releases; it runs on the CUDA 12.8 toolkit already on `PATH`.
  - `PaddleOCR-VL-1.8-GGUF.gguf` (935,768,736 bytes, SHA-256 `01583c92…414ac`) and
    `PaddleOCR-VL-1.8-GGUF-mmproj.gguf` (881,770,560 bytes, SHA-256 `7562bdda…ab567`), from
    huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8-GGUF. Full hashes are kept beside the files.
  - Server, as on the model card except the port: `llama-server --model PaddleOCR-VL-1.8-GGUF.gguf
    --mmproj PaddleOCR-VL-1.8-GGUF-mmproj.gguf --alias PaddleOCR-VL-1.8-0.9B --n-gpu-layers 99
    --host 127.0.0.1 --port 8250 --ctx-size 16384 --parallel 1`. The card's port 8118 is inside a range
    Windows reserves on this machine (8111-8210, `netsh interface ipv4 show excludedportrange`).
  - `pip install paddleocr==3.8.0 paddlex==3.8.0` without dependencies, then the two it lacked:
    `python-docx` (new in paddlex[ocr] 3.8) and `openai` (its client for the server). Engine
    `paddle-vl-1.8` (`99d752e`): PP-DocLayoutV4 on the GPU through Paddle, each region read by the server.
- **Memory and speed.** The server holds 2,219 to 2,223 MiB of the card and 94 MiB of shared memory with
  the model loaded and while reading; the card's total stayed under 2.8 GiB. Model load 63 s. One whole
  page sent straight to the server: 14.5 s once warm (10.4 s to take in 1,268 image tokens, 3.9 s to
  write 416 tokens at 107 per second); the very first request took 97 s.
- **Six E09 pages, full pipeline** (`runs/20261203-101038_paddle-vl-1.8_dev`, `--labels
  data/labels_vlcheck.jsonl`; code `f8443c4` plus the engine change committed as `99d752e`; CPU shared
  with the tesseract-lines dev run): **13 of 18 fields right**, against 10 for PaddleOCR-VL 1.6 on the
  CPU and 9 for PaddleOCR (E09). Arabic 5 of 9: ar_001_clean all three; ar_005_photo matricule and
  address; ar_008_scan none. 12 to 20 s per page after the first.
- **Why the misses, from the raw lines:** fr_009_scan `Monasir` for `Monastir`; ar_005_photo has the
  name line right (`مؤسسة الحياة للإسعاف ش.خ.١`) but its label came out garbled, so the extractor took
  another line, and a few lines came out in Uyghur-style letters (`مەھلىيات ئاساسىيە`); ar_008_scan has
  one-dot errors (`للتجدة` for `للنجدة`, `قصة` for `قفصة`) and the next section title joined the name.
- **Full dev set** (`runs/20261203-101336_paddle-vl-1.8_dev`, code `f8443c4` plus the engine change
  committed as `99d752e`; 144 images, 0 errors; CPU shared with the tesseract-lines dev run until 10:45).
  The card's total never passed 3,189 MiB (shared 243 MiB, Windows included), read by a guard that would
  have stopped the run past 1,100 MiB of shared memory. Median 16.4 s per page, longest 65.2 s.

  | Sheets with all three fields right | Clean | Scan | Photo | Total |
  |---|---|---|---|---|
  | French, PaddleOCR-VL-1.8 | 18/24 | 10/24 | 16/24 | 44/72 |
  | French, PaddleOCR (`runs/20261203-081317_paddle_dev`) | 23/24 | 18/24 | 12/24 | 53/72 |
  | Arabic, PaddleOCR-VL-1.8 | 8/24 | 5/24 | 6/24 | 19/72 |
  | Arabic, PaddleOCR | 0/24 | 0/24 | 0/24 | 0/72 |

  Arabic fields with PaddleOCR-VL-1.8: names 40/72, matricules 71/72, addresses 28/72 (PaddleOCR: 2, 71,
  3). French: names 67, matricules 71, addresses 48 (PaddleOCR: 66, 72, 55).
- **The two engines side by side, image by image.** Arabic: VL-1.8 is right on 19 sheets PaddleOCR
  misses and PaddleOCR on none. French: VL-1.8 on 9 that PaddleOCR misses, PaddleOCR on 18 that VL-1.8
  misses. Routing pages by language (PaddleOCR for French, VL-1.8 for Arabic) gives 72/144; a page counted
  right when either engine is right gives 81/144, the most any choice between the two could reach.
- **Where VL-1.8 still fails** (`python -m eval.error_split`): French addresses 19 of 24 errors after a
  good reading (extractor 17, assembly 2); Arabic names 15 of 32 after a good reading, 17 reading
  errors; Arabic addresses 16 of 44 after a good reading, 28 reading errors. So about half of what is
  left in Arabic is our extractor on VL's estimated boxes, the other half the model's reading.
- **Decided.** PaddleOCR-VL-1.8 through llama.cpp becomes the Arabic engine; PaddleOCR stays the French
  engine. Next: fit the extractor to VL's boxes (the extraction-side errors above), then measure both on
  the held-out test set.
- **Not proved.** Dev set only; generated sheets in three layouts; the photos and scans are simulated.

## E12, 2026-12-03 09:30-09:50: PaddleOCR-VL 1.6 does not run on this laptop's 4 GB GPU

- **Question.** Can PaddleOCR-VL 1.6 (958.6 M parameters, counted from the header of its
  `model.safetensors`) run on the GPU, where E07 and E09 measured 100 to 570 s per page on the CPU?
- **Setup.** `paddlepaddle-gpu==3.2.2` from the CUDA 12.6 index, installed without its NVIDIA pip
  dependencies (no disk space for them that day); it uses the CUDA 12.8 toolkit on `PATH`.
  `paddle.utils.run_check()` passes on the GPU. Paddle warns that it was built with cuDNN 9.9 while the
  machine has 9.7 (the wheel's own metadata pins `nvidia-cudnn-cu12==9.5.1.17`).
- **Read in the installed code and measured:**
  - Paddle reports `is_bfloat16_supported()` False and `is_float16_supported()` True on this GPU.
  - PaddleX loads the model in bfloat16 if the GPU supports it, otherwise in float32; there is no
    float16 path (`paddlex/inference/models/doc_vlm/predictor.py`).
  - Stock path, float32: 3,657 MiB of weights for a 4,095 MiB card where Windows already holds 382 to
    457 MiB. It cannot fit; not run.
  - `experiments/e12_vl_on_gpu.py --dtype float16` sets the predictor's dtype before the model is built.
    The model code keeps its vision encoder and projector in float32 (`_keep_in_fp32_modules`), so the
    weights take 2,767 MiB. On the first page the process used 3,514 MiB of the card and 6,830 MiB of
    shared memory: the driver spilled into system RAM (CUDA sysmem fallback). The process held
    13,281 MB of private memory, the laptop had 0.7 GB of RAM left and swapped, and no page finished in
    over six minutes. The run was stopped by hand; the memory figures were read from the Windows
    counters `GPU Process Memory` during the run. The script now logs memory while it runs and stops
    itself past 1,024 MiB of spill.
- **Why so much memory, from the code** (`paddleocr_vl/_siglip.py`): attention takes the plain path
  whenever its input is float32, and the vision encoder is always float32. Plain attention keeps a table
  of every image patch against every other. A page region is resized to at most 1,003,520 pixels, that is
  5,120 patches of 14 x 14 pixels, so one table is 16 heads x 5,120 x 5,120 x 4 bytes = 1.6 GiB, and a
  step holds more than one.
- **Decided.** PaddleOCR-VL through Paddle does not run on this GPU as installed. Ways left to test: fewer
  patches (a lower `max_pixels`, at the cost of resolution), or llama.cpp with the GGUF files the
  PaddleOCR team publishes for PaddleOCR-VL-1.8, released the same day.
- **Not proved.** Reading quality in float16: no page finished.
- **Side effect.** The tesseract-lines dev run was going on the CPU at the same time; its times for the
  images read between 09:37 and 09:45 are inflated by the swapping, so Tesseract's speed is to be
  measured with E11 on an idle machine, not taken from that run.

## E11, 2026-12-03 08:42: where the time goes on the CPU, step by step

- **Question.** Is a page slow because of the OCR model, or because of the steps around it?
- **Script.** `experiments/e11_stage_timing.py --engine paddle` and `--engine ocria` (`e1aada5`), on six dev
  images (one clean, one scan, one photo per language), CPU idle; the model load is timed apart.
- **Seen** (median seconds per page):

  | Engine | Language check | Page clean-up | OCR | Extraction | Total | First call (load + one page) |
  |---|---|---|---|---|---|---|
  | PaddleOCR 3.7, CPU | 1.10 | 0.01 | 11.37 | 0.05 | 12.83 | French 24.0, Arabic 11.3 |
  | OCRia-nano-1, CPU | 1.20 | 0.01 | 1.30 | 0.03 | 2.66 | French 1.8, Arabic 0.9 |

- **Read.** OCR is most of PaddleOCR's time; for OCRia the language check (Tesseract's script detection) is
  almost half. Page clean-up and extraction are negligible. The GPU timings are in E13 and E15.
- **Not proved.** Six images; one machine.

## E10, 2026-12-03: two regressions found by comparing dev runs image by image

- **Runs compared.** `runs/20261203-052414_ocria_dev` and `runs/20261203-053617_paddle_dev` (before the
  inversion, page-shape and wrapped-name fixes) against `runs/20261203-072843_ocria_dev` and
  `runs/20261203-073349_paddle_dev` (after them, plus the desk fix `9626aaa`).
- **Regression 1: inversion silently off for clean renders and scans.** OCRia's modern-design address
  went back to 10%. The desk fix treated every image without a found page as a photo with a desk, but a
  clean render or a scan is itself the page: its side band touches the image border and was no longer
  inverted. Fixed in `d426b5d` (the desk rule needs most of the image border to be dark); check on five
  images: clean and scanned bands inverted (31% and 30% of the page), photos' desks not inverted.
- **Regression 2: one photo no longer flattened.** On the letterhead design, names dropped from 63% to
  59% (OCRia) and 67% to 63% (PaddleOCR): all from `fr_021_photo`, where every value shifted one row
  down. The A4 check (A4 +-12%) rejected it: the camera angle squeezed the page to 1.242. Over all 48
  dev photos, the white-column crops that must be rejected measured 1.825 or more, so the range became
  1.16 to 1.70 (`b45a1ea`).
- **Method kept.** After each change, compare the fields that were right before and wrong after, per
  image, not only the totals: both regressions were hidden inside small changes of the totals.

## E09, 2026-12-03: PaddleOCR-VL on six dev images, against the other engines

- **Run.** `runs/20261203-064753_paddle-vl_dev` (`--labels data/labels_vlcheck.jsonl`: fr_003_clean,
  fr_007_photo, fr_009_scan, ar_001_clean, ar_005_photo, ar_008_scan), CPU shared with a Tesseract run,
  100 to 412 s per image.
- **Fields right out of 18, same images:** PaddleOCR-VL 10, PaddleOCR 9, OCRia 9, Gemini (reference) 17.
  French: PaddleOCR-VL 8 of 9. Arabic: 2 of 9 (the two matricules).
- **Why Arabic failed, from the raw lines in the predictions:**
  - ar_001_clean: the model's own misreading (`مجمع قرنقة الأسعاف ش.خ.1` for `مجمع قرقنة للإسعاف ش.خ.ا`)
    and a scrambled address (`القير وان 1653100 نهج المنجي سليم`);
  - ar_005_photo: the inversion step also inverted the desk around the unflattened photo (51% of the
    image) and the model read six lines; fixed for every engine (dark regions touching the border of an
    unflattened photo are left alone);
  - ar_008_scan: the modern design's cards were read as a table, most labels were lost and vowel marks
    were invented (`وَلَيْدِ الغْرِبِيَ`).
- **Decided.** E07's exact Arabic reading was one sheet and does not hold in general. On this CPU,
  PaddleOCR-VL gains about one field in 18 over PaddleOCR for 20 times the compute: not the main engine
  here. It stays as an engine and is measured on part of the held-out set, labelled as such.
  Update, 2026-12-03: not done for 1.6; PaddleOCR-VL-1.8 replaced it (E12, E13) and was measured on the
  whole held-out set (E15).
- **Not proved.** Six images.

## E08, 2026-12-03 06:45-06:55: PaddleOCR-VL on field crops (a cascade) does not work well

- **Question.** E07 showed PaddleOCR-VL reads Arabic exactly but takes minutes per page. Is it fast and
  right enough on a crop of one field, so it can re-read only flagged fields?
- **Script.** `experiments/e08_vl_on_field_crops.py runs/20261203-053617_paddle_dev ar_001_clean
  ar_002_scan ar_006_photo` (layout detection off; crops cut around PaddleOCR's value lines; CPU shared
  with the Tesseract dev run). Log of the run kept outside the repo; results below.
- **Seen.** Model start 87 s (cached). Crops took 14 to 31 s (one large crop 76 s). Readings were worse
  than on whole pages: an address came back with its parts moved (`نهج المنجي سليم القيروان 165`), another
  with numbers reordered (`4 طريق المطار كلم 6000 قابس`), one crop returned only a dash, and name crops
  pulled in neighbouring text. One crop was also cut too tight (the `3100` fell outside it).
- **Decided.** No cascade on crops. PaddleOCR-VL is used on whole pages, where E07 showed exact Arabic.
- **Not proved.** Six crops; crop choice was rough.

## E07, 2026-12-03 05:50-06:20: PaddleOCR-VL 1.6 (local document VLM) on this laptop's CPU

- **Why.** A local model that can read Arabic well, without cloud cost: the company asked for local
  OCR or VLMs. PaddleOCR-VL 1.6 (0.9B parameters, Apache 2.0) leads OmniDocBench at 96.34% (Roboflow's
  2026 ranking, https://roboflow.com/blog/best-open-source-ocr-models, read 2026-12-03) and lists Arabic
  among 111 languages (https://arxiv.org/html/2601.21957v1).
- **Setup needed.** `pip install "paddlex[ocr]==3.7.2"`, then `pip install sentencepiece==0.2.0`: version
  0.2.3 was built for protobuf 7 and PaddlePaddle 3.2 pins protobuf 6 (VersionError at load).
- **Script.** `experiments/e07_paddleocr_vl_feasibility.py` on `samples/fiche_ar.png` and
  `data/images/dev/fr_001_photo.jpg`, CPU, while two other runs used the CPU too.
- **Seen.** Model start 749 s; Arabic page 569 s; French photo 250 s. Arabic read exactly: the company name
  with its legal form `ش.ش.و.ذ.م.م` (every other local engine garbled it) and the address
  `166 نهج أبو القاسم الشابي تونس 1000`; tables come back as label/value cells. French photo: name, phone and
  matricule right, one footer word misread ("Nutricole fiscal").
- **Decided.** Too slow on this CPU for the whole set today. Next: use it only as a second reader on the
  fields the review check flags, on a crop of that field (experiment E08).
- **Not proved.** Two pages, loaded CPU; no GPU timing.
- **Correction, 2026-12-18.** PaddlePaddle does not pin protobuf 6. Versions 3.2.0 and 3.2.2 ask for
  `protobuf>=3.20.2` with no upper limit (PyPI, read 2026-12-18). sentencepiece 0.2.3 was built for
  protobuf 7.36.1 and this environment had 6.33.4. PaddleX 3.7.2 asked for any sentencepiece; 3.8.0 asks
  for one below 0.2.3. A newer protobuf was not tried.

## E06, 2026-12-03 05:40-05:50: Gemini's 504 on fr_021_clean is an endless escape loop

- **Seen.** With the 60 s limit from E05, fr_021_clean failed 4 of 4 attempts with 504
  DEADLINE_EXCEEDED. With the answer capped at 1,024 tokens, it stopped at MAX_TOKENS after 9 s instead.
- **Question.** What does the model write on this image, and what stops it?
- **Script.** `experiments/e06_gemini_json_loop.py` asks for the same image three ways (Gemini 3.8 Flash
  on Vertex AI, google-genai 3.7.0, 1,024-token cap) and prints the finish reason and the answer.
- **Seen:**

  | Request | Time | Finish | Output tokens | Answer |
  |---|---|---|---|---|
  | strict JSON schema | 7 s | MAX_TOKENS | 1,009 | `"Centre Services de Sant\u0000000…`, zeros up to the cap |
  | JSON, no schema | 2 s | STOP | 88 | the three fields right |
  | strict schema + "write accented and Arabic letters as themselves, never as backslash-u escapes" | 2 s | STOP | 102 | the three fields right |

- **Conclusion.** The company name contains "Santé". In strict schema mode the model began the accent as
  a `\u` escape and then repeated `0` until the token cap or the server deadline.
- **Changed** (`3569d4d`): the prompt rule above; a 1,024-token cap on every answer; an answer that
  stops at MAX_TOKENS is recorded with empty fields flagged `model-cut-off`, never parsed.
- **Checked.** The dev run made after the change, `runs/20261203-054515_gemini_dev` (commit `3569d4d`):
  0 answers cut off in 144 calls, fr_021_clean right on all three fields, 2 failed attempts that were
  connection errors (`ConnectTimeout`, `ConnectError`), no 429.

## E05, 2026-12-03 05:17-05:35: why the Gemini dev run froze (not rate limiting)

- **Seen.** `python -m eval.run --engine gemini --split dev` printed image 63 at 05:16:59, then nothing
  for over six minutes; the run was stopped and its unfinished folder deleted (no summary existed).
- **Question.** Was Vertex AI rate-limiting us (HTTP 429), or did a request stall?
- **Read in the installed google-genai 3.7.0 source** (`google/genai/_api_client.py`):
  - with no `retry_options`, `retry_args()` returns `stop_after_attempt(1)`: the SDK makes one attempt
    and does not retry 429s on its own;
  - with no `HttpOptions.timeout`, the HTTP client gets `timeout=None`: it waits forever.
- **Conclusion.** A 429 is an answer and comes back at once; it would have reached our own retry loop,
  which waits at most about 60 s in total (2 + 8 + 18 + 32 s) and then records an error and goes on. A
  six-minute silence therefore means a request whose answer never came: a stalled connection. Whether
  the stall was on the network or on Google's side cannot be told from this run, which logged nothing.
- **Changed.** Each request now has a 60 s time limit (`366d827`), and every failed attempt (status
  code, error type, message, wait) is written into the run manifest under `usage.failed_attempts`
  (`59c8299`). From the next run on, rate limiting would show as counted 429s.
- **Correction, 2026-12-03, after E06.** The conclusion above is wrong about the cause. The image after
  number 63 in the dev order is fr_021_clean. With the 60 s limit, that image failed 4 of 4 attempts with
  504 DEADLINE_EXCEEDED, and E06 showed that in strict JSON mode the model writes an endless escape
  sequence on it. So the six-minute silence was the model writing without end while the client, with no
  time limit, kept waiting: not a stalled connection. Still true: no 429 was seen in any Gemini run.

## E04, 2026-12-03 05:05-05:30: language detection failed on a quarter of the dev set

- **Runs.** `runs/20261203-050504_ocria_dev` and `runs/20261203-050934_tesseract-page_dev` (144 dev
  images, dataset of commit `c7a2af1`).
- **Seen.** `lang_detected_ok` was 73.6% in both: 106 of 144. Tesseract's script detection gave no
  answer on 36 images (27 photos, 8 scans, 1 clean render), and the pipeline then assumed French, so
  Arabic photos were read with French models by every engine and failed entirely.
- **Changed** (`7fdc53d`). Detection runs on the flattened page, and when it still gives nothing, one
  quick reading with Arabic and French models together counts letters (Arabic if at least 30%).
- **Measured** with a script over the same 144 images (not a full run): 143 of 144 right, about
  0.9 s per image; the one miss is a French photo taken for Arabic.
- **Consequence.** The two runs above are kept as the "before" evidence; every engine is run again
  on dev with the fix.
- **Correction, 2026-12-18.** "Failed entirely" above is too strong. On the 15 Arabic photos with no
  answer, both runs still read 8 of 15 tax IDs, which are in Latin script. Names: 0 of 15 in both.
  Addresses: 1 (OCRia) and 0 (Tesseract).

## E03, 2026-12-03 04:15-04:21: first OCRia-nano-1 runs, and three extractor bugs they exposed

- **Command.** `python -m eval.run --engine ocria --split all` on the 18-image check set (3 companies
  per language, `python -m generator.build --companies 3`, seed 2026, commit `69ce72f`).
- **First run (`runs/20261203-041725_ocria_all`): every image errored**, scored as all wrong.
  The prediction's `error` field: `TesseractNotFoundError`. Cause: language detection uses Tesseract,
  and only the Tesseract engine had told pytesseract where `tesseract.exe` is. Fixed in `15948a8`.
- **Second run (`runs/20261203-041845_ocria_all`).** French good (matricule 8/9), Arabic near zero although
  OCRia's raw lines were mostly right. Reading the raw OCR lines (kept in every prediction since
  `47eda7f`) showed three extractor bugs, fixed in `b86ab1d` and `1b0bb40`:
  1. a damaged long label ("التسمية الجتماعية") began with an exact short label, and the damaged word
     became the company name;
  2. on the modern design, the side-band address label was level with the matricule card, whose value
     became the address;
  3. "RD M/000/7319695" (one separator lost) did not parse.
- **Third run (`runs/20261203-042103_ocria_all`)**, 18 images: company name 38.9%, matricule 66.7%,
  address 33.3%, all three 22.2%; French matricule 100%, Arabic name 0%. 14 wrong fields were not
  flagged for review (confident errors).
- **Why Arabic names still fail.** OCRia garbles the legal-form abbreviations (`ش.ذ.م.م` -> `شڈم.م`,
  `ش.خ.ا` -> `شخا`); scoring is exact after normalisation, so these count as wrong. Not hidden: the
  character error rate is in `summary.json`.
- **Not proved.** 18 images. Real numbers come from the full dev set and the held-out test set.

## E02, 2026-12-03 04:05-04:13: Tesseract modes on the 18-image check set

- **Command.** `python -m eval.run --engine <engine> --split all` for `tesseract-lines` (then stacked),
  `tesseract-lines-each` (then the default per-line mode) and `tesseract-page`; dataset as E03.
- **Runs.** `runs/20261203-040548_tesseract-lines_all` (stacked), `runs/20261203-040626_tesseract-lines-each_all`
  (each line alone), `runs/20261203-041135_tesseract-page_all`.

| Mode | name | matricule | address | all three | s / image |
|---|---|---|---|---|---|
| page (psm 11) | 27.8% | 61.1% | 22.2% | 16.7% | 2.7 |
| each line alone (psm 7, ara + eng) | 38.9% | 83.3% | 38.9% | 33.3% | 17.1 |
| all lines stacked in one image (psm 4) | 22.2% | 55.6% | 27.8% | 16.7% | 2.1 |

- **Decided.** Each line alone is the Tesseract default; stacking is kept as an option
  (`tesseract-lines-stacked`, commit `1a479c6`) but rejected: 8x faster, much less accurate (photos 0%).
- **Seen.** Arabic company name and address 0% in every mode: OCR misses (dropped digits, lost
  name lines), checked in the raw OCR lines.
- **Not proved.** 18 images; one seed.

## E01, 2026-12-03 ~03:05: which Tesseract settings read an Arabic sheet?

- **Question.** Tesseract read French sheets well but lost text on Arabic ones. Is it a setting?
- **Script.** `experiments/e01_tesseract_arabic_modes.py`, run from the repo root.
- **Input.** `samples/fiche_ar.png` made at commit `a514b43` by `python -m generator.build --companies 3`
  (seed 2026). Later commits changed the sheets: check out `a514b43` to get the same image.
- **Models.** At that time `models/tessdata_std` held the files of the Tesseract installer:
  `ara` = tessdata `ara` (sha256 starts 2005976778bbc14f), `eng` = tessdata_fast `eng` (7d4322bd2a774972),
  `osd` from the installer (9cf5d576fcc47564, matches neither public repo). `best` = tessdata_best.
  Since then `std` is the pinned public `tessdata` set; a re-run may differ slightly for `eng`.
- **Seen (E01, `ara+eng`, whole page).** Of 24 combinations (models std/best x modes 3, 4, 6, 11 x
  grey / Otsu black-and-white / 1.5x enlarged), none found the company name, the matricule and the street
  number together. Modes 3 and 4 with Otsu found name + matricule (std) or the matricule only (best);
  modes 6 and 11 mostly found nothing of the three; `166` was never found.
- **Seen (raw text, mode 4, borders removed).** With `ara+eng`, the English model takes over Arabic
  words: `الصحية` came out as `ays al`, the name line as `AS فرقنة للخدمات all حرة`. Leading digits
  of Arabic lines were dropped: `166 نهج` -> `6 نهج`, `10 000 دينار` -> `0 000 دينار`.
- **Seen (E01b, each line read alone, mode 7).** With `ara` alone the Arabic lines were right, including
  `10 000 دينار`; with `eng` alone the matricule line was exactly `0686589/V P M/000`.
  The weak step left was finding the lines: Tesseract's own layout step missed the name line and the
  first address line.
- **Decided.** Build our own line finder and read each line alone, with `ara` for the text and `eng` as
  a second reading for the matricule (decision record 0005). Keep Tesseract's whole-page mode as the
  baseline so the gain can be measured on the full set.
- **Not proved.** One clean sheet. Nothing here says how either mode does on scans or photos.

## E00, 2026-12-03 02:45: can the installed Tesseract read a clean Arabic sheet?

- **Script.** `experiments/e00_smoke_tesseract_arabic.py` (renders `experiments/e00_smoke_sheet_ar.html`).
- **Seen.** Name and address read correctly with `ara`. The matricule `1234567/K/A/M/000`:
  - `ara`: `4///1/1/000/1234567|` (the Arabic model has no Latin letters);
  - `ara+eng`: `K/A/M/000/1234567`.
- **First reading, wrong, corrected the same night.** At 02:50 the moved order was blamed on OCR.
  Looking at the rendered image showed the browser itself displays it that way inside an Arabic line
  (the Unicode bidirectional text rule); Tesseract read the image faithfully. See decision record 0003.
- **Decided.** The matricule reader rebuilds the value from its parts using the official format, in any
  order (decision record 0003).
