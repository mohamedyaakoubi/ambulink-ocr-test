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
