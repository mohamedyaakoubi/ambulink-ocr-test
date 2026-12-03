# 0003: Read the matricule by its official format, in any order

**Status:** Accepted, 2026-12-03

## Context
Format: 7 digits, key letter (never I, O, U), VAT code (A, P, B, D, N), category (M, P, N, C, E),
3-digit branch, written `1234567/K/A/M/000`. Sources: the DGI file specification on jibaya.tn and
https://lookuptax.com/docs/tax-identification-number/tunisia-tax-id-guide (read 2026-12-03). The key
formula is not public. What reaches the parser varies: separators change or vanish, and inside an
Arabic line the parts move (experiment E00).

## Decision
`ambulink_ocr/matricule.py` finds the 7-digit number, then the three letters next to the 3-digit branch:
letters before the branch keep their order, letters after it (a fully reversed line) are flipped back.
Common misreads are fixed (O/0, I/1, S/5, B/8). A branch with no real digit (`OOO`) is refused, because
otherwise ordinary three-letter words could pass as numbers.

## Consequences
- Any order the display or the OCR produces is handled, and a wrong format is caught (`format_ok`).
- The key letter cannot be checked, so a misread key letter that is still a valid letter passes.
- Tests: `tests/test_matricule.py`, including the real outputs of E00.

## Update, 2026-12-03: sources re-checked in a browser
LookupTax lists the category codes M, P, N; gesty.tn ("Une lettre parmi M, P, C, N ou E", article of
16 Oct 2026) and clic2up list M, P, C, N, E, and the sources give different meanings for N and P. The
reader accepts all five letters. The official DGI list was not found during this test, so the category
check is only as good as these secondary sources. The earlier citation of a DGI PDF on jibaya.tn came
from a search summary and was not opened; it is dropped.
