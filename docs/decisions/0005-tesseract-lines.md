# 0005: Tesseract: own line finder, each line read alone, two models on Arabic

**Status:** Accepted as the Tesseract baseline, 2026-12-03 (measured: see the update).

## Context
Experiment E01: on Arabic sheets, whole-page Tesseract missed lines, dropped leading digits, and with
`ara+eng` turned Arabic words into English nonsense; read alone, each line came out right with `ara`,
and the matricule line exactly right with `eng`.

## Decision
Mode "lines": flatten the page (photo), set the text height to about 32 pixels, remove table borders,
find text lines with OpenCV, and read each line alone (mode 7). On Arabic pages each line is read with
`ara` (the text) and `eng` (a second reading, used by the matricule reader). Mode "page"
(whole page, mode 11) stays as the baseline.

## Not proved yet
E01 used one clean sheet. A first try on damaged sheets showed the line finder taking specks as lines
and over-enlarging the page (52 s for one scan). The decision stands only if the full dev set says so.

## Update, 2026-12-03: measured on the full sets
Line mode beat page mode on every set, sheets with all three fields right: dev 29 against 17 of 144
(`runs/20261203-092718_tesseract-lines_dev`, `runs/20261203-091956_tesseract-page_dev`), test 23 against 17
of 96 (`runs/20261203-115726_tesseract-lines_test`, `runs/20261203-115227_tesseract-page_test`). It stays
the Tesseract mode. Both read no Arabic sheet fully right, and line mode is slow on noisy scans: it starts
one Tesseract call per piece its line finder cuts, so fr_015_scan took over 1,100 s on dev and fr_028_scan
808 s on test (corrected 2026-12-18 from the run files: this text first said ar_031_scan took over 20
minutes; it took 385 s). Tesseract is a baseline here; the main engine is PaddleOCR-VL-1.8 (decision 0009).
