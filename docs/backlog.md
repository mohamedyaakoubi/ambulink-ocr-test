# Backlog

Open work, newest decisions first. Each done item names its commit. Dates are 2026-12-03 (deadline
23:59 Tunis time) unless written otherwise.

## Now
- [ ] Full dataset: 40 companies per language, 240 images (144 dev, 96 held-out test), seed 2026.
- [ ] Every engine on the dev set; read the errors; fix only what is general; log each change.
- [ ] Calibrate the review threshold on dev (errors caught against review load).
- [ ] Held-out test set: every engine once, after the last change. Those are the reported numbers.
- [ ] Docker image: build and run it here before committing the Dockerfile.
- [ ] README: approach, results with and without the legal-form step, difficulties, limits, reproduction.
- [ ] Real photos: the two sheets photographed on a screen, and printed sheets photographed; answers typed by hand once.
- [ ] Publish the repository and send the reply.

## Done
- [x] Matricule parser by format, any order (`731e043`, `a094221`), separators lost (`b86ab1d`).
- [x] Text cleaning and comparison key (`f6bafe5`).
- [x] Generator: data, layouts, rendering, damage (`a514b43`); Arabic numbers (`d25c104`); stamps, logos,
      watermarks, patterns (`ef39273`); Augraphy damage (`3679b53`); layouts redesigned from public
      examples (`24ab6f1`); build info (`69ce72f`).
- [x] Pinned Tesseract models (`959e492`); pinned packages (`7b9fb90`).
- [x] Engines: Tesseract page / lines / stacked (`7829748`, `1a479c6`), OCRia-nano-1 (`fd25220`),
      PaddleOCR (`7d7f869`), Gemini on Vertex (`d17fe8c`).
- [x] Extractor (`ec8171a`) and its fixes from reading real errors (`1b0bb40`, `b6434a1`, and later).
- [x] Evaluation with manifests (`4080c10`); strict / raw / with-forms scores (`fc768eb`).
- [x] FastAPI endpoint (`253533b`).
- [x] Decision records 0001-0008; experiment log E00-E03.
