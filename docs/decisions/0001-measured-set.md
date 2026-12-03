# 0001: Measure on a generated set, not only on the two requested sheets

**Status:** Accepted, 2026-12-03

## Context
The test asks for two fake company sheets (French, Arabic), the extraction of three fields into JSON,
the accuracy and the difficulties. Two clean sheets give 100% or nothing: they cannot measure anything.
The real topic (ING-02) targets 95% correct key fields on phone photos.

## Decision
The two requested sheets are made and shown (`samples/`). Next to them, a generator makes a set of
fictitious sheets with known answers: French and Arabic, three conditions (clean, scan, photo),
varied layouts and designs. 60% of the companies form a dev set, used while improving the extractor;
40% form a held-out test set, scored only at the end. The reported accuracy is the held-out score.

## Consequences
- Accuracy means something and can be split by language, condition, layout and design.
- The set is synthetic: same generator for dev and test, so the score measures reading under these
  layouts, not unseen real documents. Said in the README.
- Real photos of the sheets (on a screen, and printed) are a separate, hand-labelled check.
