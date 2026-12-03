# 0007: Sheet design from public examples; no imitation of official forms

**Status:** Accepted, 2026-12-03

## Context
Goal: sheets designed at the level of current template tools (Canva), based on real public examples.
Public examples looked at on 2026-12-03 (Bing Images: "fiche signalétique entreprise modèle",
"بطاقة إرشادات المؤسسة نموذج", "canva company fact sheet template one page"):
- French company sheets: header box with logo, title and a Ref/Version/Date box; numbered dark section
  bars ("SECTION 1 : IDENTIFICATION GÉNÉRALE"); dense four-column label/value grids; checkboxes;
  "Fait à ..., le ..."; stamp and signature; "Page 1/1".
- Arabic forms: header block in the top-right corner, dotted lines to fill, boxed grids.
- Canva fact sheets: coloured side band with logo and contacts, large title, rounded info cards with
  icons, accent shapes.
The earlier sheets were plain tables with logos, stamps, watermarks and patterns (commit `ef39273`).

## Decision
Three layouts modelled on those patterns: an administrative form, a modern Canva-like sheet, and a
letterhead. Every sheet is the fictitious company's own information sheet and says it is fictitious.

## Rejected: copying official government forms
No ministry logo, no copy of the real "carte d'identification fiscale" or registry extract. A fake that
looks like a real government record could mislead if it left this test.
