# Decision records

One file per significant decision: its context, the decision and its consequences. This follows the
ADR (architecture decision record) process of AWS Prescriptive Guidance, which says "Project members
should create an ADR for every architecturally significant decision"
(https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html,
read 2026-12-03).

House rules on top of that: a changed decision is amended in place with a dated `## Update` or
`## Superseded` section (no new file), a rejected option keeps its record, and every record that rests
on a test says what the test does not prove.

| # | Decision | Status |
|---|---|---|
| 0001 | Measure on a generated set, not only on the two requested sheets | Accepted |
| 0002 | Render sheets with a browser engine; how Arabic text is displayed | Accepted, updated |
| 0003 | Read the matricule by its official format, in any order | Accepted |
| 0004 | Paper and camera damage: Augraphy with mild settings plus own geometry | Accepted |
| 0005 | Tesseract: own line finder, each line read alone, two models on Arabic | Accepted as the baseline, updated |
| 0006 | Engines compared; LayoutLM not used; local only, Gemini as reference; PaddleOCR-VL added, then 1.8 | Accepted, updated |
| 0007 | Sheet design from public examples; no imitation of official forms | Accepted |
| 0008 | Rewrite damaged legal forms from the official list; score with and without | Accepted |
| 0009 | PaddleOCR-VL-1.8 through llama.cpp; first routed by language, then for both languages | Accepted, updated |
