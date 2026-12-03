# 0005: Tesseract: own line finder, each line read alone, two models on Arabic

**Status:** Proposed, 2026-12-03, being measured.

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
