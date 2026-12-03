# 0009: Read Arabic pages with PaddleOCR-VL-1.8 through llama.cpp, French pages with PaddleOCR

**Status:** Accepted, 2026-12-03

## Context
- On the dev set no classic engine read a single Arabic sheet fully right: PaddleOCR 0 of 72 sheets,
  2 names and 3 addresses of 72. `python -m eval.error_split` showed 91% of its Arabic name errors and
  94% of its address errors are reading errors, so no extractor change could fix them.
- PaddleOCR-VL 1.6 read Arabic somewhat better but took 100 to 570 s per page on the CPU (E07, E09), and
  on this laptop's GPU (GTX 1650 Max-Q, 4 GB, no bf16) Paddle loads it in float32 and it spills into
  system RAM (E12).
- PaddleOCR-VL-1.8 came out on 2026-12-03 with official BF16 GGUF files for llama.cpp. Served by
  `llama-server`, it holds 2.2 GB of the card and reads a page in about 16 s (E13).
- Dev set, sheets with all three fields right (E13): French, PaddleOCR 53/72 against VL-1.8 44/72;
  Arabic, PaddleOCR 0/72 against VL-1.8 19/72. After the extractor fixes of E14, VL-1.8 reaches 86/144.

## Decision
- Engine `routed`: the language found before OCR sends French pages to PaddleOCR (PP-OCRv6) and Arabic
  pages to PaddleOCR-VL-1.8 (layout model PP-DocLayoutV4 through Paddle, recognition by llama-server).
- PaddleOCR-VL-1.8 runs through llama.cpp, not through Paddle, on GPUs without bf16. On a GPU with bf16
  and enough memory, Paddle's own path or vLLM, as the PaddleOCR documentation describes, are options.
- Both engines stay available alone (`paddle`, `paddle-vl-1.8`) so the choice can be measured again.
- Gemini stays a reference only (decision 0006).

## Consequences
- A second program, `llama-server`, has to run beside the API, with the two GGUF files (1.8 GB); the
  setup is in `requirements.txt` and E13.
- A wrong language decision sends a page to the weaker engine. Language detection was right on 143 of
  144 dev images (E04).

## What this does not prove
- The comparison rests on generated sheets in three layouts with simulated scans and photos; the
  held-out test set and the real phone photos are the check.
- The vendor's Arabic figure (MDPBench 76.26 for 1.6 and 94.20 for 1.8) is theirs; on our dev set the
  Arabic gain is from 0 to 19 sheets of 72 before extractor fixes.

## Update, 2026-12-03 (later): PaddleOCR-VL-1.8 for both languages
The routing above was chosen from dev results taken before the extractor fixes of E14. Replayed with
the fixed extractor (`python -m eval.replay`), the dev set gives, sheets with all three fields right:

| Dev set | French (72) | Arabic (72) | Total |
|---|---|---|---|
| PaddleOCR | 53 | 2 | 55 |
| PaddleOCR-VL-1.8 | 58 | 28 | 86 |
| Routed | 53 | 28 | 81 |

(PaddleOCR's Arabic count was 0 when this update was written; the word-joining fix of E16 made it 2.
PaddleOCR 3.7 and 3.8 give the same OCR text on all 144 dev images, `runs/20261203-135309_paddle_dev`, so
the version change between its dev and test runs does not affect the comparison.)

So PaddleOCR-VL-1.8 alone is the main engine. The decision rests on the dev set; the held-out test set
was not used to choose. PaddleOCR stays the fast option for French pages (about 2 s against about 16 s on
this GPU). Engine `routed` stays in the code and in the test results as the measured alternative.
