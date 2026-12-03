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
| PaddlePaddle / PaddleOCR | 3.2.0 (CPU) / 3.7.0 |
| LiteParse (OCRia-nano-1) | 2.21.5 |

---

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
