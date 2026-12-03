# 0006: Engines compared; LayoutLM not used

**Status:** Accepted, 2026-12-03

## Decision
Four engines read the same set, with the same field extractor:
1. Tesseract 5.5 (named in the topic; best classic engine on Arabic in KITAB-Bench, ACL 2025 Findings,
   https://arxiv.org/html/2502.14949v2, Table 6: character error rate 0.54).
2. PaddleOCR 3.7 (named in the topic; PP-OCRv6 for Latin, PP-OCRv5 Arabic model).
3. OCRia-nano-1 through LiteParse (open weights, 8.1M parameters, CPU, released 23 November 2026;
   https://www.llamaindex.ai/blog/introducing-ocria-nano-1). Its report gives no Arabic score.
4. Gemini on Vertex AI, reading the image straight to JSON, as the accuracy ceiling (best on Arabic in
   KITAB-Bench: 0.13). Real company and health documents would leave the company's servers; that is a
   data-protection decision, said in the README.

## Rejected: LayoutLM
Named in the topic. It needs labelled training documents and a GPU to fine-tune; for three labelled
fields it adds cost and no accuracy. It becomes useful for many document types with varied layouts
(the real PFE: vehicle cards, insurance, licences).

## Update, 2026-12-03: the proposed solution is local; Gemini is a reference row only
The topic asks for local OCR or vision-language models: documents should not leave the company's
servers, and a cloud model costs money on every page. Gemini stays in the tables only as a labelled
reference ("cloud, not proposed"), to show how far the local pipeline is from the best available
reading. Its accuracy is measured; its cost per page is not stated until checked on Google's price page.

## Update, 2026-12-03: PaddleOCR-VL 1.6 added (engine 5)
The classic engines fail on Arabic names and addresses even on clean prints (PaddleOCR dev run
`runs/20261203-053617_paddle_dev`: Arabic clean, all three fields right on 0 of 24). PaddleOCR-VL 1.6,
a 0.9B document VLM under Apache 2.0, read the Arabic showcase sheet's name (with its legal form) and
address exactly (E07). It takes minutes per page on this laptop's CPU and seconds on a GPU server, so it
is the quality option for production on a GPU; on crops of single fields it read worse (E08), so it is
used on whole pages only.

### What this does not prove
E07 was two pages. Its scores on the held-out set are in the README, on the images it could read in
the time available.

## Update, 2026-12-03 (later): PaddleOCR-VL-1.8 replaces 1.6 for Arabic
PaddleOCR-VL 1.6 does not fit this laptop's 4 GB GPU through Paddle (E12), and its CPU speed rules it out.
PaddleOCR-VL-1.8, released the same day, runs on that GPU through llama.cpp (E13) and becomes the Arabic
engine of the routed setup: decision 0009. Engine `paddle-vl` stays pinned to 1.6 so earlier runs keep
their meaning.
