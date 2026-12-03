# 0002: Render sheets with a browser engine; how Arabic text is displayed

**Status:** Accepted, 2026-12-03. Updated the same day (below).

## Context
Arabic letters must be joined and ordered right to left. Pillow alone needs an extra shaping library
on Windows. A browser does both, like a word processor.

## Decision
Sheets are HTML, rendered to PNG by Playwright driving the Edge browser already on Windows
(`channel="msedge"`; Playwright's own Chromium is not downloaded).

## Consequences
- The bidirectional text rule applies, as in Word. A matricule typed straight into an Arabic line
  displays as `K/A/M/000/1234567`. Real documents can show this, so on half of the Arabic sheets of the
  measured set the matricule is left that way on purpose (recorded per sheet as
  `matricule_ltr_isolated`), and the other half isolate it as left-to-right text.
- Rendering depends on the Edge version (fonts, shaping). The version is in `docs/experiments.md`.

## Update, 2026-12-03: number groups flipped on Arabic sheets (bug, fixed)
A visual review found that `10 000 دينار` displayed as `000 10`. Space-separated digit groups are flipped by the
same rule. Fix (commit `d25c104`): every number group in an Arabic value, the RNE number and the
`N°` header are isolated as left-to-right text. Only the matricule keeps the deliberate two displays.
