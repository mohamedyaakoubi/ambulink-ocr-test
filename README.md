# AmbuLink ING-02 test: reading company sheets in French and Arabic

The test asks for two fictitious company sheets as images, one in French and one in Arabic, the
automatic extraction of the company name, the matricule fiscal and the address into JSON, the accuracy
obtained and the difficulties met.

This repository answers it in two parts:

1. **The two sheets and their JSON** (`samples/`), read by the local pipeline.
2. **A measurement that means something.** Two clean sheets give 100% or nothing, so a generator makes
   240 fictitious sheets with known answers, in French and Arabic, clean, scanned and photographed, in
   three page designs. 144 are used to build the system (dev set) and 96 are kept aside to measure it
   (test set). 68 phone photos of sheets shown on a screen check the result on a real camera.

Everything here is fictitious: names, numbers and addresses are invented, and every sheet says so.

## Results in short

Held-out test set, 96 sheets, read by local models only on a laptop GPU (GTX 1650 Max-Q, 4 GB):

| Field | Right | |
|---|---|---|
| Matricule fiscal | 94/96 (98%) | read by its official format |
| Company name | 81/96 (84%) | French 45/48, Arabic 36/48 |
| Address | 63/96 (66%) | French 42/48, Arabic 21/48 |
| All three on one sheet | 58/96 (60%) | French 41/48 (85%), Arabic 17/48 (35%) |

Main engine: **PaddleOCR-VL-1.8** (0.9B document model, Apache 2.0, released 2026-12-03), served by
llama.cpp on the GPU. Run: [`runs/20261203-112821_paddle-vl-1.8_test`](runs/20261203-112821_paddle-vl-1.8_test).

- **French is close to the 95% goal on key fields; Arabic is not.** The matricule passes it in both
  languages because it is Latin letters and digits. Arabic names and addresses are the real gap.
- **Before PaddleOCR-VL-1.8, no local engine read a single Arabic sheet fully right on the dev set**
  (PaddleOCR 0 of 72). With it: 28 of 72 on dev, 17 of 48 on test.
- **Every wrong field is sorted into "read wrong" or "read right, extracted wrong"** (below). For
  Arabic addresses, 16 of 27 errors are reading errors: that part needs a better or fine-tuned model,
  and is the measured case for fine-tuning in the PFE.
- Each field also carries `needs_review`. On the test set, 34 of 288 fields were wrong without being
  flagged: a review screen catches the rest.

## The two requested sheets

`samples/fiche_fr.png` and `samples/fiche_ar.png`, read with
`python -m ambulink_ocr.pipeline samples/fiche_ar.png --engine paddle-vl-1.8` (output shortened):

```json
{"result": {"company_name": "Ets Assistance Médicale El Baraka SARL",
            "matricule_fiscal": "8966454/L/D/M/000",
            "address": "175, Avenue Hédi Chaker 3011 Sakiet Eddaier"},
 "lang_detected": "fr", "engine": "paddle-vl-1.8"}
```

```json
{"result": {"company_name": "شركة قرقنة للخدمات الصحية ش.ش.و.ذ.م.م",
            "matricule_fiscal": "0686589/V/P/M/000",
            "address": "166 نهج أبو القاسم الشابيتونس 1000"},
 "lang_detected": "ar", "engine": "paddle-vl-1.8"}
```

The French sheet is right on all three fields. On the Arabic sheet the name and matricule are exact; in
the address the model dropped the line break between the street and the city (`الشابيتونس`): it is in
the model's own table output, so the scorer counts it wrong. This is shown as it came out.

Each field also has a confidence, `needs_review`, the source of the value and the raw text before
clean-up (`details`), which is what a review screen shows.

## Results

Held-out test set, 96 sheets (48 French, 48 Arabic; 32 clean, 32 scanned, 32 photographed), never used while building the system. Tables made by `python -m eval.report`; every row links to its run folder.

| Engine | Run | Images | Company name | Matricule | Address | All three | Name, strict text | Name with legal-form list | Wrong but not flagged | Seconds per image |
|---|---|---|---|---|---|---|---|---|---|---|
| paddle-vl-1.8 (PaddleOCR-VL-1.8, local GPU through llama.cpp) | [`20261203-112821_paddle-vl-1.8_test`](runs/20261203-112821_paddle-vl-1.8_test) | 96 | 81/96 (84%) | 94/96 (98%) | 63/96 (66%) | 58/96 (60%) | 81/96 (84%) | 81/96 (84%) | 34 of 288 fields | 11.44 |
| routed (PaddleOCR for French, PaddleOCR-VL-1.8 for Arabic) | [`20261203-111056_routed_test`](runs/20261203-111056_routed_test) | 96 | 79/96 (82%) | 95/96 (99%) | 62/96 (65%) | 55/96 (57%) | 79/96 (82%) | 79/96 (82%) | 35 of 288 fields | 10.68 |
| paddle | [`20261203-122746_paddle_test`](runs/20261203-122746_paddle_test) | 96 | 46/96 (48%) | 96/96 (100%) | 44/96 (46%) | 40/96 (42%) | 46/96 (48%) | 61/96 (64%) | 61 of 288 fields | 12.68 |
| ocria | [`20261203-114904_ocria_test`](runs/20261203-114904_ocria_test) | 96 | 36/96 (38%) | 81/96 (84%) | 46/96 (48%) | 26/96 (27%) | 35/96 (36%) | 41/96 (43%) | 78 of 288 fields | 2.09 |
| tesseract-lines | [`20261203-115726_tesseract-lines_test`](runs/20261203-115726_tesseract-lines_test) | 96 | 35/96 (36%) | 82/96 (85%) | 31/96 (32%) | 23/96 (24%) | 34/96 (35%) | 35/96 (36%) | 27 of 288 fields | 38.91 |
| tesseract-page | [`20261203-115227_tesseract-page_test`](runs/20261203-115227_tesseract-page_test) | 96 | 34/96 (35%) | 65/96 (68%) | 25/96 (26%) | 17/96 (18%) | 33/96 (34%) | 35/96 (36%) | 20 of 288 fields | 3.1 |
| gemini (cloud reference, not proposed) | [`20261203-131403_gemini_test`](runs/20261203-131403_gemini_test) | 96 | 96/96 (100%) | 96/96 (100%) | 96/96 (100%) | 96/96 (100%) | 94/96 (98%) | 96/96 (100%) | 0 of 288 fields | 5.03 |

**By language** (all three fields right)

| Engine | ar | fr |
|---|---|---|
| paddle-vl-1.8 | 17/48 (35%) | 41/48 (85%) |
| routed | 17/48 (35%) | 38/48 (79%) |
| paddle | 3/48 (6%) | 37/48 (77%) |
| ocria | 0/48 (0%) | 26/48 (54%) |
| tesseract-lines | 0/48 (0%) | 23/48 (48%) |
| tesseract-page | 0/48 (0%) | 17/48 (35%) |
| gemini | 48/48 (100%) | 48/48 (100%) |

**By condition** (all three fields right)

| Engine | clean | photo | scan |
|---|---|---|---|
| paddle-vl-1.8 | 23/32 (72%) | 18/32 (56%) | 17/32 (53%) |
| routed | 24/32 (75%) | 15/32 (47%) | 16/32 (50%) |
| paddle | 18/32 (56%) | 11/32 (34%) | 11/32 (34%) |
| ocria | 13/32 (41%) | 8/32 (25%) | 5/32 (16%) |
| tesseract-lines | 13/32 (41%) | 8/32 (25%) | 2/32 (6%) |
| tesseract-page | 7/32 (22%) | 5/32 (16%) | 5/32 (16%) |
| gemini | 32/32 (100%) | 32/32 (100%) | 32/32 (100%) |

- **Times are not clean timings:** several runs shared the CPU. Measured alone, on this GPU: PaddleOCR about 2 s per page, PaddleOCR-VL-1.8 about 16 s; on the CPU, OCRia about 2.7 s and PaddleOCR about 12.8 s (experiment E11).
- PaddleOCR's test run was made on the CPU: on the GPU its memory grew past the 4 GB card on these pages (E15).
- Gemini read the 96 sheets with 96 requests, 141,440 input and 10,104 output tokens, and no failed request.
- The dev set gave the same picture: PaddleOCR-VL-1.8 86 of 144 sheets (60%), test 58 of 96 (60%), so the extractor fixes made on dev hold on unseen sheets.

### Real phone photos

| Engine | Run | Images | Company name | Matricule | Address | All three | Name, strict text | Name with legal-form list | Wrong but not flagged | Seconds per image |
|---|---|---|---|---|---|---|---|---|---|---|
| paddle-vl-1.8 (PaddleOCR-VL-1.8, local GPU through llama.cpp) | [`20261203-115932_paddle-vl-1.8_all`](runs/20261203-115932_paddle-vl-1.8_all) | 68 | 39/68 (57%) | 54/68 (79%) | 15/68 (22%) | 13/68 (19%) | 37/68 (54%) | 39/68 (57%) | 46 of 204 fields | 20.16 |
| routed (PaddleOCR for French, PaddleOCR-VL-1.8 for Arabic) | [`20261203-125955_routed_all`](runs/20261203-125955_routed_all) | 68 | 28/68 (41%) | 55/68 (81%) | 10/68 (15%) | 7/68 (10%) | 24/68 (35%) | 28/68 (41%) | 44 of 204 fields | 10.41 |
| paddle | [`20261203-122504_paddle_all`](runs/20261203-122504_paddle_all) | 68 | 12/68 (18%) | 50/68 (74%) | 6/68 (9%) | 5/68 (7%) | 10/68 (15%) | 17/68 (25%) | 31 of 204 fields | 1.7 |
| ocria | [`20261203-131149_ocria_all`](runs/20261203-131149_ocria_all) | 68 | 12/68 (18%) | 43/68 (63%) | 4/68 (6%) | 0/68 (0%) | 11/68 (16%) | 13/68 (19%) | 32 of 204 fields | 1.96 |

**By language** (all three fields right)

| Engine | ar | fr |
|---|---|---|
| paddle-vl-1.8 | 1/42 (2%) | 12/26 (46%) |
| routed | 1/42 (2%) | 6/26 (23%) |
| paddle | 0/42 (0%) | 5/26 (19%) |
| ocria | 0/42 (0%) | 0/26 (0%) |

**By condition** (all three fields right)

| Engine | screen_photo |
|---|---|
| paddle-vl-1.8 | 13/68 (19%) |
| routed | 7/68 (10%) |
| paddle | 5/68 (7%) |
| ocria | 0/68 (0%) |

The photos show sheets of the dev set on a laptop screen, taken with a phone, many of them on purpose
badly lit, blurred or at an angle. They test the camera, not new content.

### Where the errors come from

`python -m eval.error_split` searches the raw OCR text saved in each run for the true value:

- **extractor**: the value was read word for word, but the extraction took something else;
- **assembly**: every word was read, but not together (split, reordered, mixed with other text);
- **reader**: words are missing or misread. Only these can be fixed by a better or fine-tuned model.

Test set:

| Field | PaddleOCR-VL-1.8: right / extraction-side / reading | PaddleOCR: right / extraction-side / reading |
|---|---|---|
| French name | 45 / 3 / 0 | 43 / 4 / 1 |
| French address | 42 / 4 / 2 | 40 / 7 / 1 |
| Arabic name | 36 / 8 / 4 | 3 / 6 / 39 |
| Arabic address | 21 / 11 / 16 | 4 / 1 / 43 |

Read: PaddleOCR's Arabic failure is the reading itself (39 and 43 reading errors), so no extraction
rule could fix it. With PaddleOCR-VL-1.8, about half of what is left in Arabic is still reading
(misread dots and letters, lost line breaks), the other half extraction on the model's estimated boxes.
"Reader" is an upper bound: a harmless spelling difference that survives normalisation also counts.

## How it works

```
image ─► language ─► page clean-up ─► OCR model ─────────────► field extraction ─► checks ─► JSON
         (FR / AR)    flatten photo,    PaddleOCR-VL-1.8:          labels, rows,        matricule
                      lighten dark      layout model finds the     columns, wrapped     format,
                      bands (OpenCV)    blocks, each block read     values               review flag
                                        by llama-server on GPU
```

- **Language.** Tesseract's script detection on the flattened page, with a letter count when it gives
  no answer: right on 143 of 144 dev images.
- **Page clean-up (OpenCV).** A photographed sheet is warped flat when a page with A4 proportions is
  found; dark coloured bands are inverted so the text is dark on light. Doing this before the language
  check raised it from 106 to 143 of 144 correct.
- **OCR.** PaddleOCR 3.8 runs the layout model PP-DocLayoutV4 on the GPU and sends each block to
  `llama-server` (llama.cpp), which holds PaddleOCR-VL-1.8 from its official GGUF files in 2.2 GB of
  the card. Other engines sit behind the same interface (`ambulink_ocr/engines/`).
- **Field extraction** (`ambulink_ocr/extract.py`) is the same for every engine: French and Arabic
  labels found exactly or approximately, the value on the same row or just below, an address over
  several lines.
- **Checks.** The matricule is read by its official format (7 digits, a key letter that is never I, O
  or U, a VAT code, a category, a 3-digit branch), in any order: inside an Arabic line the Unicode
  bidirectional rule displays `1234567/K/A/M/000` as `K/A/M/000/1234567`.

### Engines compared

| Engine | Kind | Runs on | Role here |
|---|---|---|---|
| PaddleOCR-VL-1.8 | 0.9B document vision-language model | laptop GPU, through llama.cpp | **main engine** |
| PaddleOCR 3.8 (PP-OCRv6 French, PP-OCRv5 Arabic) | classic OCR | GPU or CPU | fast option for French: about 2 s a page on the GPU |
| Routed | PaddleOCR for French, PaddleOCR-VL-1.8 for Arabic | GPU | measured alternative |
| OCRia-nano-1 (via LiteParse) | small OCR model | CPU only | fastest CPU option |
| Tesseract 5.5 | classic OCR | CPU only | baseline named in the topic |
| PaddleOCR-VL 1.6 | earlier version of the main model | CPU here | replaced: does not fit a 4 GB GPU through Paddle |
| Gemini 3.8 Flash | cloud model | Google | **reference only**: shows what is reachable; not proposed, because documents would leave the company and every page costs money |

LayoutLM was considered and not used: it labels words that OCR has already read, so it cannot fix
misread Arabic, it needs fine-tuning on labelled pages, and its public models are licensed for
non-commercial use only (CC BY-NC-SA 4.0). It fits later, once reading is good.

## What this laptop can run

Measured on a GTX 1650 Max-Q (4,095 MiB, Turing, compute capability 7.5; Windows holds about 400 MiB):

- **No bf16 on this GPU** (Paddle reports `is_bfloat16_supported()` False). Paddle then loads
  PaddleOCR-VL in float32: 3,657 MiB of weights, which cannot fit. Forced to float16 it spilled 6.8 GB
  into system RAM on one page and the laptop swapped: its vision encoder stays in float32 and uses
  plain attention, 1.6 GiB per attention table at the page-size limit (experiment E12).
- **llama.cpp runs the same family in 2.2 GB**, about 16 s per page; with PaddleOCR's French models
  and the layout model loaded too, the card peaked at 3,868 MiB (E13).
- PaddleOCR alone reads a page in about 2 s on the GPU (11 s on the CPU), but on the 2,000-pixel test
  pages its memory grew past the card, so its test run was made on the CPU.
- Rule of thumb for this card, weights only, about 1 GiB kept for working memory: float16 about 1.4B
  parameters, 8-bit about 2.5B, 4-bit about 4.5B. Document models need more working memory for the
  image, so only a test on the card is a real answer.

## Difficulties met

Each one was found in a measured run or a logged experiment (`docs/experiments.md`, E00 to E14).

1. **Arabic reading is the hard part, not image quality.** On clean Arabic prints the classic engines
   missed the name and address almost every time (PaddleOCR: 2 names, 3 addresses of 72), while the
   matricule, in Latin script, was read on almost every sheet. Their errors were reading errors (above).
2. **The order of mixed Arabic and Latin text.** In an Arabic line `1234567/K/A/M/000` displays as
   `K/A/M/000/1234567` and `10 000` as `000 10`. The matricule reader rebuilds the value by its format;
   the sheets isolate other numbers.
3. **The best local model did not fit the GPU at first.** Without bf16, Paddle loads PaddleOCR-VL in
   float32; forcing float16 spilled into RAM. llama.cpp with the official GGUF files solved it (E12,
   E13). A memory guard now stops any run that spills.
4. **A new model needs its extractor adjusted.** PaddleOCR-VL gives table cells boxes as wide as their
   column, writes page icons as symbols (`☎`, `⦿`), and once wrote a name as a LaTeX formula. Four fixes,
   each replayed on every engine's saved output and kept only when nothing broke, took it from 63 to 86
   of 144 dev sheets (E14).
5. **Language detection.** Script detection gave no answer on a quarter of the dev photos, which were
   then read with French models; detecting on the flattened page plus a letter count fixed it (E04).
6. **Designed documents are harder than plain forms.** The "modern" design, with a dark side band and
   cards, scored lowest for every engine until dark regions were inverted and the band kept when a
   photo is flattened.
7. **An engine's own confidence is a weak review signal.** Classic engines were often sure of wrong
   values; agreement between two engines was a better signal.
8. **A cloud model can loop.** In strict JSON mode Gemini wrote the `é` of `Santé` as an escape and
   repeated `0` until the server's deadline; it was never rate limiting (E05, E06).

## Limits of this measurement

- **Synthetic data.** Dev and test sheets come from the same generator, so the score measures reading
  these three designs, not unseen real documents. Real AmbuLink documents (registrations, vehicle
  cards, insurance, licences, handwriting) are the real test.
- **The real photos show screens, not paper,** and their sheets come from the dev set.
- **Printed text only;** no handwriting was generated.
- **One laptop GPU.** On a 4 GB card PaddleOCR-VL-1.8 should have the GPU to itself: another GPU
  program can push its model out to RAM, which slows its next request.
- **The legal-form column is an upper bound:** the Arabic forms on the official list are exactly the
  forms in the data (decision record 0008).

## What I would do in the PFE

1. **A labelled set of real documents** from AmbuLink's partners, with consent, checked by hand, so
   every version is measured on the same documents.
2. **A review screen** that shows only the fields flagged by the format checks, low confidence or
   disagreement between two engines.
3. **Fine-tuning, where the error split says it pays:** the Arabic reading errors (16 of 27 Arabic
   address errors on the test set) by fine-tuning PaddleOCR-VL (0.9B, Apache 2.0) on AmbuLink's
   documents and Arabic text; the extraction-side errors by better rules first, and later a layout model
   trained on labelled pages, with a licence that allows commercial use.
4. **Document types and dates:** classify each document, read expiry dates, flag expired documents.
5. **Data protection:** documents stay on AmbuLink's servers; no cloud model in production.

## Reproduce

```bash
python -m venv .venv && .venv/Scripts/activate      # Python 3.11
pip install -r requirements.txt                      # then the PaddlePaddle and OpenCV steps at its top
python scripts/get_models.py                         # Tesseract models, checked by SHA-256
python -m pytest -q                                  # unit tests

# PaddleOCR-VL-1.8: llama.cpp build b12939 (CUDA 12.4 x64 zip from github.com/ggml-org/llama.cpp
# releases) and the two GGUF files from huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8-GGUF
llama-server --model PaddleOCR-VL-1.8-GGUF.gguf --mmproj PaddleOCR-VL-1.8-GGUF-mmproj.gguf \
  --alias PaddleOCR-VL-1.8-0.9B --n-gpu-layers 99 --host 127.0.0.1 --port 8250 --ctx-size 16384 --parallel 1

AMBULINK_DEVICE=gpu python -m eval.run --engine paddle-vl-1.8 --split test   # -> runs/<id>/
python -m eval.report runs/<id> [runs/<id> ...]      # the tables above
python -m eval.error_split runs/<id>                 # reader or extractor, per field
python -m eval.replay runs/<id>                      # re-score saved OCR output after an extractor change
python -m ambulink_ocr.pipeline samples/fiche_ar.png --engine paddle-vl-1.8   # one image to JSON
```

Every run folder holds a manifest (commit, command, device, package versions, model and dataset
SHA-256), the predictions with the raw OCR lines, per-image scores and summaries. Every experiment is in
`docs/experiments.md` and every design decision in `docs/decisions/`. A `Dockerfile` reproduces the
CPU engines; the container reaches `llama-server` on the host for PaddleOCR-VL-1.8.

## Credits and licences

PaddleOCR, PaddleOCR-VL 1.6 and 1.8 (Apache 2.0), llama.cpp (MIT), Tesseract (Apache 2.0), OCRia-nano-1
by LlamaIndex (modified Open RAIL-M; copy in `third_party/`; evaluation and publishing results are
allowed research uses; product use has revenue, funding and competing-service limits), LiteParse
(Apache 2.0), OpenCV (Apache 2.0), Augraphy (MIT), Playwright (Apache 2.0). Gemini was used through
Vertex AI as a reference only.
