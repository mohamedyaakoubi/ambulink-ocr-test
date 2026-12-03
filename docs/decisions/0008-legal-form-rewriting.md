# 0008: Rewrite damaged legal forms from the official list, and report scores with and without it

**Status:** Accepted, 2026-12-03

## Context
On Arabic sheets every engine read the root of the company name correctly but lost the dots and
spacing of the legal-form abbreviation: `ش.ذ.م.م` came out as `ش ذمم`, `ش.خ.ا` as `شخ.ا`. A first fix
rewrote these to their full spelling. That fix was written after looking at errors on the data being
scored, and its list held exactly the three forms the generator prints. On a held-out set made by the
same generator it would look perfect. That is circular, and it inflates the score.

Two questions decide whether such a rule is honest:
1. Is the set of valid values closed and official, like the matricule's format? Tunisian legal forms
   are fixed by law, so yes.
2. Does every new kind of error need a new rule? For open text (names, addresses) yes, and rules do not
   scale; the answers there are a better OCR model and the review screen. A closed official list is
   the one case where one rule covers the field.

## Decision
- The list comes from the law, not from the generator: the seven forms of the Code des sociétés
  commerciales (law 2000-93), Arabic names verbatim from the section titles of the official Arabic
  text published by the CMF (read 2026-12-03). Arabic abbreviations are formed by one rule, the initials
  of the official name, because the code defines none.
- Ambiguous abbreviations are never rewritten. SNC and société en participation share `ش.م`; SCS and
  SCA share `ش.م.ب`. So in Arabic the list holds SARL, SUARL and SA only; it happens to equal the
  generator's three forms. In French it also holds SNC, SCS, SP and SCA.
- Only a tail of short tokens is rewritten, and only when its letters match one form exactly.
- Scoring keeps the extracted value before the rewrite (`raw_value`). The main score is on the raw
  value; "with legal-form list" is a separate column; a strict exact-text score sits next to both.

## What this does not prove
That the rule helps on real documents. On this synthetic set the Arabic forms in the list are exactly
the forms in the data, so the "with legal-form list" column is an upper bound for this step.
