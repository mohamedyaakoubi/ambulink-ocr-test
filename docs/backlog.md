# Backlog

Open work, newest decisions first. Each done item names its commit. Dates are 2026-12-03 (deadline
23:59 Tunis time) unless written otherwise.

## Now
- [ ] Fix the line finder on damaged sheets: specks taken as lines, text-height estimate, crop from grey (0005).
- [ ] Field extractor (labels, rows, matricule from both readings) and its tests.
- [ ] Pipeline + run manifest (`runs/<id>/manifest.json`: commit, command, versions, model hashes, seed, dataset hash).
- [ ] Scoring: exact match after normalisation, character error rate, by engine / language / condition / design.
- [ ] Engines: PaddleOCR, OCRia-nano-1, Gemini (Vertex).
- [ ] Full dataset: 60 companies per language, dev/test split.
- [ ] README: approach, results, difficulties, limits, how to reproduce. FastAPI endpoint.
- [ ] Real photos: the two sheets photographed on a screen, and printed sheets photographed; answers typed by hand once.
- [ ] Publish the repository and send the reply.

## Done
- [x] Matricule parser by format, any order (`731e043`, comment fixed `a094221`).
- [x] Text cleaning and comparison key (`f6bafe5`).
- [x] Generator: data, layouts, rendering, damage (`a514b43`); Arabic numbers fix (`d25c104`);
      stamps, logos, watermarks, patterns (`ef39273`); Augraphy damage (`3679b53`).
- [x] Pinned Tesseract models (`959e492`).
- [x] Layouts redesigned from public examples: form, modern, letterhead (decision 0007), with more distractor fields.
