<div align="center">

# AmbuLink OCR test

**Reads the company name, the matricule fiscal and the address from French and Arabic company sheets into JSON, with local models only.**

[![Python 3.11](https://img.shields.io/badge/Python-3.11-1b64be)](requirements.txt)
[![OCR: PaddleOCR-VL-1.8](https://img.shields.io/badge/OCR-PaddleOCR--VL--1.8-1b64be)](#how-it-works)
[![Runs on: a 4 GB laptop GPU](https://img.shields.io/badge/runs%20on-a%204%20GB%20laptop%20GPU-1b64be)](#what-this-laptop-can-run)
[![Data: fictitious](https://img.shields.io/badge/data-fictitious-1b64be)](#limits-of-this-measurement)
[![Licence: MIT](https://img.shields.io/badge/Licence-MIT-1b64be)](LICENSE)

[Results](#results) · [The two sheets](#the-two-requested-sheets) · [Difficulties met](#difficulties-met) · [How it works](#how-it-works) · [Run it](#run-it) · [Experiment log](docs/experiments.md)

<sub>My answer to AmbuLink's practical test for the PFE topic ING-02. Every name, number and address in this repository is invented.</sub>

</div>

> [!NOTE]
> **State on 3 December 2026.** The pipeline reads both languages and returns the three fields with a
> review flag each. It was measured on 96 generated sheets kept aside while it was built, and on 68 phone
> photos. French is close to usable; Arabic names and addresses are the open problem. The 64 unit tests
> pass, and the Docker image was built and checked.

**The two requested sheets, read by the pipeline.** Above each sheet: what the pipeline returned for
each field, right or wrong. On the sheet: where each field sits. The Arabic address came back with two
words glued into one.

<img src="docs/img/hero.jpg" alt="The French and the Arabic company sheet side by side. Above the French sheet: 3 of 3 fields right, with the returned company name, matricule fiscal and address. Above the Arabic sheet: 2 of 3 fields right; the returned address is marked wrong, with the glued word highlighted and the note: two words joined. On each sheet, a blue box marks the company name, an orange box the matricule fiscal and a green box the address">

## Why two sheets were not enough

The test asks for two sheets and the accuracy obtained. Two clean sheets can only score 100%, 50% or
0% per field, and anything can be tuned to them. So a generator made 240 fictitious sheets with known
answers, in French and Arabic, in three page designs, clean, scanned and photographed: 144 to build the
system (the dev set) and 96 kept aside to measure it (the test set). 68 phone photos of sheets on a screen
check it on a real camera. Every number below comes from a run folder in [`runs/`](runs/), which records
how it was produced.

## Results

**Held-out test set, 96 sheets, read on a laptop GPU (GTX 1650 Max-Q, 4 GB).** Main engine:
PaddleOCR-VL-1.8, a 0.9B document model under Apache 2.0, released on 3 December 2026.

| Field | Right | French | Arabic |
|---|---|---|---|
| Matricule fiscal | 94/96 (98%) | 47/48 | 47/48 |
| Company name | 81/96 (84%) | 45/48 | 36/48 |
| Address | 63/96 (66%) | 42/48 | 21/48 |
| All three on one sheet | 58/96 (60%) | 41/48 (85%) | 17/48 (35%) |

- **French:** matricule 98%, name 94%, address 88%. The 95% goal is met for the matricule in both
  languages, which is Latin letters and digits. Arabic names and addresses are the real gap.
- **Arabic before and after:** before PaddleOCR-VL-1.8, no local engine read a single Arabic sheet fully
  right on the dev set (PaddleOCR: 2 of 72 after every extractor fix). With it: 28 of 72 on dev, 17 of 48
  on test.
- **It holds on unseen sheets:** 86 of 144 dev sheets (60%), 58 of 96 test sheets (60%).
- **Review flag:** each field carries `needs_review`. On the test set, 34 of 288 fields were wrong
  without being flagged; a review screen catches the rest.

**Every engine on the same 96 test sheets.** Gemini is a paid cloud model, shown only as a reference
for what is reachable: it is not proposed, because the documents would leave the company.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/results-dark.png">
  <img src="docs/img/results-light.png" alt="Bar chart of sheets with all three fields right on the test set, French and Arabic out of 48 each: PaddleOCR-VL-1.8 41 and 17; routed 38 and 17; PaddleOCR 37 and 3; OCRia-nano-1 26 and 0; Tesseract line mode 23 and 0; Tesseract page mode 17 and 0; Gemini 3.8 Flash, cloud reference, 48 and 48.">
</picture>

### Results by environment

**Sheets with all three fields right, per environment and language.** Test set: 16 French and 16 Arabic
sheets per environment, 96 in total. Real phone photos: 68 photos of sheets on a screen (26 French, 42
Arabic).

| Engine | Language | Clean | Scanned | Photographed | Test total | Real phone photos |
|---|---|---|---|---|---|---|
| **PaddleOCR-VL-1.8** | French | 14/16 | 12/16 | 15/16 | 41/48 | 12/26 |
|  | Arabic | 9/16 | 5/16 | 3/16 | 17/48 | 1/42 |
|  | Both | **23/32** | **17/32** | **18/32** | **58/96** | **13/68** |
| Routed (PaddleOCR for French, VL-1.8 for Arabic) | French | 15/16 | 11/16 | 12/16 | 38/48 | 6/26 |
|  | Arabic | 9/16 | 5/16 | 3/16 | 17/48 | 1/42 |
|  | Both | **24/32** | **16/32** | **15/32** | **55/96** | **7/68** |
| PaddleOCR | French | 15/16 | 11/16 | 11/16 | 37/48 | 5/26 |
|  | Arabic | 3/16 | 0/16 | 0/16 | 3/48 | 0/42 |
|  | Both | **18/32** | **11/32** | **11/32** | **40/96** | **5/68** |
| OCRia-nano-1 | French | 13/16 | 5/16 | 8/16 | 26/48 | 0/26 |
|  | Arabic | 0/16 | 0/16 | 0/16 | 0/48 | 0/42 |
|  | Both | **13/32** | **5/32** | **8/32** | **26/96** | **0/68** |
| Tesseract, line mode | French | 13/16 | 2/16 | 8/16 | 23/48 | not run |
|  | Arabic | 0/16 | 0/16 | 0/16 | 0/48 | not run |
|  | Both | **13/32** | **2/32** | **8/32** | **23/96** | not run |
| Tesseract, page mode | French | 7/16 | 5/16 | 5/16 | 17/48 | not run |
|  | Arabic | 0/16 | 0/16 | 0/16 | 0/48 | not run |
|  | Both | **7/32** | **5/32** | **5/32** | **17/96** | not run |
| Gemini 3.8 Flash (cloud reference) | French | 16/16 | 16/16 | 16/16 | 48/48 | not run |
|  | Arabic | 16/16 | 16/16 | 16/16 | 48/48 | not run |
|  | Both | **32/32** | **32/32** | **32/32** | **96/96** | not run |

**PaddleOCR-VL-1.8, field by field, per environment and language:**

| Field | Language | Clean | Scanned | Photographed | Test total | Real phone photos |
|---|---|---|---|---|---|---|
| Company name | French | 14/16 | 15/16 | 16/16 | 45/48 | 22/26 |
|  | Arabic | 14/16 | 12/16 | 10/16 | 36/48 | 17/42 |
|  | Both | **28/32** | **27/32** | **26/32** | **81/96** | **39/68** |
| Matricule fiscal | French | 16/16 | 15/16 | 16/16 | 47/48 | 21/26 |
|  | Arabic | 16/16 | 15/16 | 16/16 | 47/48 | 33/42 |
|  | Both | **32/32** | **30/32** | **32/32** | **94/96** | **54/68** |
| Address | French | 15/16 | 12/16 | 15/16 | 42/48 | 12/26 |
|  | Arabic | 10/16 | 6/16 | 5/16 | 21/48 | 3/42 |
|  | Both | **25/32** | **18/32** | **20/32** | **63/96** | **15/68** |

- French holds up in every simulated environment (14, 12 and 15 of 16 sheets fully right); Arabic drops
  from 9 of 16 on clean pages to 3 of 16 on photos, almost all of it in the address.
- The matricule reads the same in both languages (47 of 48 each), because it is Latin letters and digits.
- The real phone photos are much harder than the simulated ones (blur, glare, a screen's pixels): French
  12 of 26 sheets, Arabic 1 of 42. The matricule still comes through on 54 of 68.
- Tesseract and Gemini were not run on the real photos.

<details>
<summary><b>All test-set tables</b>: every field, the strict and legal-form scores, by language and condition</summary>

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

- **Times are not clean timings:** several runs shared the CPU. Measured with the machine to itself:
  PaddleOCR-VL-1.8 15.6 s per French page and 5.7 s per Arabic page, PaddleOCR on the GPU 2.3 s per
  French page (experiment E15); on the CPU, PaddleOCR 12.8 s and OCRia 2.7 s per page (E11).
- PaddleOCR's test run was made on the CPU: on the GPU its memory grew past the 4 GB card on these pages
  (E15). PaddleOCR 3.7 and 3.8 give the same text on all 144 dev images.
- Gemini read the 96 sheets with 96 requests, 141,440 input and 10,104 output tokens, and no failed
  request.

</details>

**What the engines had to read.** One French and one Arabic company: the clean render, the simulated
scan and photo, and a real phone photo of the same sheet on a screen.

<img src="docs/img/conditions.jpg" alt="A grid of eight pages. Top row, a French sheet: clean, scanned with specks and grey bands, photographed at an angle on a blue background, and a real phone photo of a screen. Bottom row, an Arabic sheet with a green side band in the same four versions; the real photo is blurred and dark.">

**On the 68 real phone photos** (sheets of the dev set on a laptop screen, many of them badly lit,
blurred or at an angle), PaddleOCR-VL-1.8 got all three fields right on 13 (French 12 of 26, Arabic 1 of
42, Arabic names 17 of 42); PaddleOCR on 5, OCRia on 0.

<details>
<summary><b>Real-photo tables</b></summary>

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

</details>

### Where the errors come from

**Reading or extraction?** `python -m eval.error_split` looks for the true value in the raw text each
engine read. If the value is not there, the model misread it. If it is there, the extraction lost it.
Only reading errors can be fixed by a better or fine-tuned model.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/errors-dark.png">
  <img src="docs/img/errors-light.png" alt="Two panels of stacked bars, 48 test sheets per bar, split into right, extraction-side and reading errors. PaddleOCR: French name 43, 4, 1; French address 40, 7, 1; Arabic name 3, 6, 39; Arabic address 4, 1, 43. PaddleOCR-VL-1.8: French name 45, 3, 0; French address 42, 4, 2; Arabic name 36, 8, 4; Arabic address 21, 11, 16.">
</picture>

| Field | PaddleOCR-VL-1.8: right / extraction-side / reading | PaddleOCR: right / extraction-side / reading |
|---|---|---|
| French name | 45 / 3 / 0 | 43 / 4 / 1 |
| French address | 42 / 4 / 2 | 40 / 7 / 1 |
| Arabic name | 36 / 8 / 4 | 3 / 6 / 39 |
| Arabic address | 21 / 11 / 16 | 4 / 1 / 43 |

PaddleOCR's Arabic failure is the reading itself, so no extraction rule could fix it. With
PaddleOCR-VL-1.8, about half of what is left in Arabic is reading (misread dots and letters, lost line
breaks) and half is extraction on the model's estimated cell boxes. "Reading" is an upper bound: a
harmless spelling difference that survives normalisation also counts as one.

## The two requested sheets

[`samples/fiche_fr.png`](samples/fiche_fr.png) and [`samples/fiche_ar.png`](samples/fiche_ar.png), read
with `python -m ambulink_ocr.pipeline samples/fiche_fr.png --engine paddle-vl-1.8`. The full output, with
the raw OCR lines, is in [`samples/fiche_fr.result.json`](samples/fiche_fr.result.json) and
[`samples/fiche_ar.result.json`](samples/fiche_ar.result.json); the expected answers are in
[`samples/truth.json`](samples/truth.json).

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
the address the model dropped the line break between the street and the city (`الشابيتونس`). It is in the
model's own table output, so the scorer counts it wrong. Each field also has a confidence,
`needs_review`, its source and the raw text before clean-up (`details` in the files): what a review
screen shows.

## How it works

A Mermaid diagram (a text-based chart that GitHub draws):

```mermaid
flowchart LR
    img["Image<br/>scan, photo or render"] --> lang["Language check<br/>Tesseract script detection"]
    lang --> clean["Page clean-up<br/>OpenCV: flatten, lighten dark bands"]
    clean --> layout["Layout<br/>PP-DocLayoutV4 finds the blocks"]
    layout --> read["Reading<br/>PaddleOCR-VL-1.8 on llama-server, GPU"]
    read --> extract["Field extraction<br/>labels, rows, columns"]
    extract --> checks["Checks<br/>matricule format, review flag"]
    checks --> json[("JSON")]
```

1. **Language.** Tesseract's script detection on the flattened page, with a count of Arabic and Latin
   letters when it gives no answer. Detecting on the flattened page plus the letter count raised correct
   detection from 106 to 143 of 144 dev images (experiment E04).
2. **Page clean-up (OpenCV).** A photographed sheet is warped flat when a page with A4 proportions is
   found; dark coloured bands are inverted so the text is dark on light.
3. **Layout and reading.** PaddleOCR 3.8 runs the layout model PP-DocLayoutV4 and sends each block to
   `llama-server` (llama.cpp), which holds PaddleOCR-VL-1.8 from its official GGUF files in 2.2 GB of
   the GPU.
4. **Field extraction** (`ambulink_ocr/extract.py`), the same for every engine: French and Arabic labels
   found exactly or approximately, then the value on the same row or just below, an address over
   several lines.
5. **Checks.** The matricule is read by its official format (7 digits, a key letter that is never I, O
   or U, a VAT code, a category, a 3-digit branch), in any order: inside an Arabic line, the Unicode
   bidirectional rule displays `1234567/K/A/M/000` as `K/A/M/000/1234567`.

### Engines compared

| Engine | Kind | Runs on | Role here |
|---|---|---|---|
| PaddleOCR-VL-1.8 | 0.9B document vision-language model | laptop GPU, through llama.cpp | **main engine** |
| PaddleOCR 3.8 (PP-OCRv6 French, PP-OCRv5 Arabic) | classic OCR | GPU or CPU | fast option for French: 2.3 s a page on the GPU |
| Routed | PaddleOCR for French, PaddleOCR-VL-1.8 for Arabic | GPU | measured alternative |
| OCRia-nano-1 (through LiteParse) | small OCR model | CPU only | fastest CPU option |
| Tesseract 5.5 | classic OCR | CPU only | baseline named in the topic |
| PaddleOCR-VL 1.6 | earlier version of the main model | CPU here | replaced: does not fit a 4 GB GPU through Paddle |
| Gemini 3.8 Flash | cloud model | Google | **reference only**: not proposed, because documents would leave the company and every page costs money |

LayoutLM was considered and not used: it labels words that OCR has already read, so it cannot fix
misread Arabic; it needs fine-tuning on labelled pages; and its public models are licensed for
non-commercial use only (CC BY-NC-SA 4.0). It fits later, once reading is good.

## What this laptop can run

Measured on a GTX 1650 Max-Q (4,095 MiB, Turing, compute capability 7.5; Windows holds about 400 MiB):

- **No bf16 on this GPU** (Paddle reports `is_bfloat16_supported()` False). Paddle then loads
  PaddleOCR-VL in float32: 3,657 MiB of weights, which cannot fit. Forced to float16 it spilled 6.8 GB
  into system RAM on one page: its vision encoder stays in float32 and uses plain attention, 1.6 GiB per
  attention table at the page-size limit (experiment E12).
- **llama.cpp runs the same model family in 2.2 GB:** 15.6 s per French page and 5.7 s per Arabic page.
  With PaddleOCR's models and the layout model on the card too, it peaked at 3,868 MiB (E15).
- **PaddleOCR alone** reads a French page in 2.3 s on the GPU and 12.8 s on the CPU (E11, E15), but on
  the 2,000-pixel test pages its GPU memory grew past the card, so its test run was made on the CPU.
- **Rule of thumb for this card,** weights only, keeping about 1 GiB for working memory: float16 about
  1.4B parameters, 8-bit about 2.5B, 4-bit about 4.5B. Document models need more working memory for the
  image, so only a test on the card is a real answer.

## Difficulties met

Each one was found in a measured run or a logged experiment ([`docs/experiments.md`](docs/experiments.md), E00 to E16).

1. **Arabic reading is the hard part, not image quality.** On clean Arabic prints the classic engines
   missed the name and address almost every time, while the matricule, in Latin script, was read on
   almost every sheet. Their errors are reading errors (above).
2. **The order of mixed Arabic and Latin text.** In an Arabic line `1234567/K/A/M/000` displays as
   `K/A/M/000/1234567` and `10 000` as `000 10`. The matricule reader rebuilds the value by its format;
   the sheets isolate other numbers.
3. **The best local model did not fit the GPU at first.** Without bf16, Paddle loads PaddleOCR-VL in
   float32; forcing float16 spilled into RAM. llama.cpp with the official GGUF files solved it (E12,
   E13). The E12 script now stops itself once 1 GiB has spilled.
4. **A new model needs its extractor adjusted.** PaddleOCR-VL gives table cells boxes as wide as their
   column, writes the page's small icons as symbol characters before a value, and once wrote a name as a LaTeX formula. Three of
   the fixes, each replayed on every engine's saved output and kept only when nothing broke, took it from
   63 to 86 of 144 dev sheets; the fourth shows only in new runs (E14).
5. **Word boxes in the wrong order.** PaddleOCR returns some Arabic labels as separate words, and a word a
   few pixels higher was never joined to its neighbour, so the label was missed (E16).
6. **Language detection.** Script detection gave no answer on 36 of the 144 dev images, and they were
   read with French models. That was wrong for the 15 Arabic photos among them. Detecting on the
   flattened page and counting letters fixed it (E04).
7. **Designed documents are harder than plain forms.** The "modern" design, with a dark side band and
   cards, scored lowest for every engine until dark regions were inverted and the band kept when a photo
   is flattened.
8. **An engine's own confidence is a weak review signal.** Classic engines were often sure of wrong
   values, and PaddleOCR-VL gives no confidence per line at all.
9. **A cloud model can loop.** In strict JSON mode Gemini wrote the `é` of `Santé` as an escape and
   repeated `0` until the server's deadline; it was never rate limiting (E05, E06).

## Limits of this measurement

- **Synthetic data.** Dev and test sheets come from the same generator, so the score measures reading
  these three designs, not unseen real documents. Real AmbuLink documents (registrations, vehicle cards,
  insurance, licences, handwriting) are the real test.
- **The real photos show screens, not paper,** and their sheets come from the dev set.
- **Printed text only;** no handwriting was generated.
- **One laptop GPU.** On a 4 GB card PaddleOCR-VL-1.8 should have the GPU to itself: another GPU program
  can push its model out to system RAM, which slows its next request.
- **The legal-form column is an upper bound:** the Arabic forms on the official list are exactly the
  forms in the data (decision record 0008).

## What I would do in the PFE

1. **A labelled set of real documents** from AmbuLink's partners, with consent, checked by hand, so every
   version is measured on the same documents.
2. **A review screen** that shows only the fields flagged by the format checks, low confidence or
   disagreement between two engines.
3. **Fine-tuning where the error split says it pays:** the Arabic reading errors (16 of 27 Arabic address
   errors on the test set), by fine-tuning PaddleOCR-VL (0.9B, Apache 2.0) on AmbuLink's documents and
   Arabic text. The extraction-side errors first by better rules, later by a layout model trained on
   labelled pages, with a licence that allows commercial use.
4. **Document types and dates:** classify each document, read expiry dates, flag expired documents.
5. **Data protection:** documents stay on AmbuLink's servers; no cloud model in production.

## Run it

You need Python 3.11, Tesseract 5.5 and, for the main engine, an NVIDIA GPU with CUDA 12.

```bash
python -m venv .venv && .venv/Scripts/activate    # Python 3.11
pip install -r requirements.txt                    # then the PaddlePaddle and OpenCV steps at its top
python scripts/get_models.py                       # Tesseract models, checked by SHA-256
python -m pytest -q                                # unit tests
```

PaddleOCR-VL-1.8 is served by llama.cpp: build b12939 (the CUDA 12.4 x64 zip from
[ggml-org/llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases)) and the two GGUF files
from [PaddlePaddle/PaddleOCR-VL-1.8-GGUF](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8-GGUF):

```bash
llama-server --model PaddleOCR-VL-1.8-GGUF.gguf --mmproj PaddleOCR-VL-1.8-GGUF-mmproj.gguf \
  --alias PaddleOCR-VL-1.8-0.9B --n-gpu-layers 99 --host 127.0.0.1 --port 8250 --ctx-size 16384 --parallel 1
```

| Command | What it does |
|---|---|
| `python -m ambulink_ocr.pipeline samples/fiche_ar.png --engine paddle-vl-1.8` | one image to JSON |
| `AMBULINK_DEVICE=gpu python -m eval.run --engine paddle-vl-1.8 --split test` | one engine on the test set, into a new `runs/` folder |
| `python -m eval.report runs/<run> [runs/<run> ...]` | the result tables above |
| `python -m eval.error_split runs/<run>` | reading or extraction error, per field |
| `python -m eval.replay runs/<run>` | re-score a run's saved OCR output after an extractor change |
| `python scripts/make_figures.py` | redraw the figures of this page from committed files |
| `uvicorn api.app:app` | the same pipeline behind an HTTP endpoint, `POST /extract` |

| Variable | What it sets |
|---|---|
| `AMBULINK_DEVICE` | `cpu` (default) or `gpu`, for the Paddle models |
| `AMBULINK_VL_SERVER` | address of llama-server, default `http://127.0.0.1:8250/v1` |
| `GCP_PROJECT`, `GCP_LOCATION`, `GOOGLE_APPLICATION_CREDENTIALS` | only for the Gemini reference ([`.env.example`](.env.example)) |

**Docker.** The [`Dockerfile`](Dockerfile) reproduces the CPU engines. For PaddleOCR-VL-1.8, the container
reaches llama-server on the host:

```bash
docker build -t ambulink-ocr .
docker run --rm ambulink-ocr pytest -q
docker run --rm -e AMBULINK_VL_SERVER=http://host.docker.internal:8250/v1 ambulink-ocr python -m ambulink_ocr.pipeline samples/fiche_ar.png --engine paddle-vl-1.8
```

Checked on 3 December 2026 (image 4.52 GB): the tests pass in the container, and PaddleOCR and
PaddleOCR-VL-1.8 give the same results as on the host.

## Tests

64 unit tests (`python -m pytest -q`), all passing on 3 December 2026: the matricule reader, text
normalisation, the generator, the extractor (each fix comes with the test that failed before it), the
page clean-up, the engines' output parsing, the API and the evaluation tools.

## Documentation

| Doc | What's in it |
|---|---|
| [`docs/experiments.md`](docs/experiments.md) | every experiment, E00 to E16: question, command, what was seen, what was decided |
| [`docs/decisions/`](docs/decisions/) | one record per design decision, with what its test does not prove |
| [`docs/backlog.md`](docs/backlog.md) | open work, and the done work with its commits |
| [`runs/`](runs/) | every measured run: manifest (commit, versions, device, model and data hashes), predictions with the raw OCR lines, scores |

## Author

Built by **Mohamed Yaakoubi**: [mohamedyaakoubi.com](https://mohamedyaakoubi.com) · [GitHub](https://github.com/mohamedyaakoubi)

## Licence and credits

This repository is under the [MIT licence](LICENSE). The models are downloaded at setup and keep their
own licences: PaddleOCR, PaddleOCR-VL 1.6 and 1.8 (Apache 2.0), llama.cpp (MIT), Tesseract (Apache 2.0),
OCRia-nano-1 by LlamaIndex (modified Open RAIL-M, copy in [`third_party/`](third_party/); evaluation and
publishing results are allowed research uses; product use has revenue, funding and competing-service
limits), LiteParse (Apache 2.0), OpenCV (Apache 2.0), Augraphy (MIT), Playwright (Apache 2.0). Gemini
was used through Vertex AI as a reference only.
