# Backlog

Open work, newest decisions first. Each done item names its commit. Dates are 2026-12-03 unless written
otherwise.

## Open
- [ ] Calibrate the review flag on the dev set (errors caught against fields shown to a person).
      PaddleOCR-VL gives no per-line confidence (its engine sets 0.9), so for the main engine the flag
      comes only from the format checks and empty fields: calibration needs another signal, such as
      agreement with a second engine or the model's token probabilities.
- [ ] Extraction on PaddleOCR-VL output: about half of the remaining Arabic errors on the test set are
      extraction-side (`python -m eval.error_split`). Table cells carry estimated boxes (equal columns):
      the model's HTML structure could be used directly instead of positions.
- [ ] Language check: Tesseract's script detection takes about 1.2 s of every page (E11). Try the letter
      count first and Tesseract only when it is unsure; keep 143 of 144 right (E04).
- [ ] PaddleOCR on a 4 GB GPU: its memory grows with large pages until it spills (E15). Try a memory
      limit or smaller input pages before using it on the GPU for whole sets.
- [ ] Printed sheets photographed with a phone (the real photos so far show sheets on a screen).
- [ ] Real documents from partners, with consent, labelled by hand: the only test that says how the
      system does on AmbuLink's documents.
- [ ] Fine-tuning, where the error split says it pays: the Arabic reading errors (16 of 27 Arabic address
      errors on the test set). A layout model for the extraction side only with a licence that allows
      commercial use (LayoutLM's public models are CC BY-NC-SA 4.0).
- [ ] Publish the repository and send the reply.

## Done
- [x] Word boxes of one line joined in reading order (`9c9ab51`, E16).
- [x] README rewritten around the test-set results (`420037b`), figures drawn from committed files
      (`c7a64b8`, `4e137c9`), MIT licence (`6046f50`).
- [x] Dockerfile built and checked: tests, PaddleOCR and PaddleOCR-VL-1.8 through the host's
      llama-server give the host's results (`47550ae`).
- [x] Held-out test set and real photos with every engine, Gemini as the reference (E15; runs committed
      in `288d79b`, `b66d53a`, `4f3fc9f`, `393dc8b`, `d576200`, `472b9d1`).
- [x] Extractor fixes for PaddleOCR-VL output, each measured by replay (`08b1f34`, `3a4366a`, `710ecfd`,
      `a1546d4`; E14); replay tool (`c638386`); error split (`3cd827f`).
- [x] PaddleOCR-VL-1.8 through llama.cpp on the 4 GB GPU (`99d752e`, E13); routed engine (`ee323c7`);
      decision 0009.
- [x] PaddleOCR-VL 1.6 on the GPU measured: does not fit through Paddle (E12).
- [x] Full dataset: 40 companies per language, 240 images (144 dev, 96 held-out test), seed 2026; 68 real
      phone photos of dev sheets on a screen.
- [x] Every engine on the dev set, errors read, general fixes only, regressions found by image-by-image
      comparison (E10).
- [x] Matricule parser by format, any order (`731e043`, `a094221`), separators lost (`b86ab1d`).
- [x] Text cleaning and comparison key (`f6bafe5`).
- [x] Generator: data, layouts, rendering, damage (`a514b43`); Arabic numbers (`d25c104`); stamps, logos,
      watermarks, patterns (`ef39273`); Augraphy damage (`3679b53`); layouts redesigned from public
      examples (`24ab6f1`); build info (`69ce72f`).
- [x] Pinned Tesseract models (`959e492`); pinned packages (`7b9fb90`, then PaddleOCR 3.8 in `59cbacf`).
- [x] Engines: Tesseract page / lines / stacked (`7829748`, `1a479c6`), OCRia-nano-1 (`fd25220`),
      PaddleOCR (`7d7f869`), Gemini on Vertex (`d17fe8c`), PaddleOCR-VL (`99d752e`).
- [x] Extractor (`ec8171a`) and its fixes from reading real errors (`1b0bb40`, `b6434a1`, and later).
- [x] Evaluation with manifests (`4080c10`); strict / raw / with-forms scores (`fc768eb`).
- [x] FastAPI endpoint (`253533b`).
- [x] Decision records 0001-0009; experiment log E00-E16.
