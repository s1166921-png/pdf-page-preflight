# PDF Row Grounding Mini-Benchmark
**Pilot preview v0.1 • 4 fictional PDFs • 6 pages • 13 labelled rows**

**Reading every amount does not prove it belongs to the right row.** This pilot reproduces PDF parsing failures without company or customer data. It does not train a model, rank OCR engines, verify cell coordinates, or test an accounting system.

| Fixture | What a parser should do |
| --- | --- |
| row-boundary.pdf | Keep the first page's wrapped label with its amount, but do not join genuinely separate rows on page 2. |
| scan-with-footer.pdf | Recover two raster-only rows even when the footer contains selectable text. |
| swap-control.pdf | Keep identical page amount tokens tied to the right labels. The deliberately swapped predictions are in JSONL, not a modified PDF. |
| statement-boundary.pdf | Keep lookalike pages separate: they have different statement IDs and currencies. |

## Quick start

Python 3.10+ is enough to score, with no packages or network.

    python score.py labels.jsonl oracle.jsonl
    python score.py labels.jsonl swap-predictions.jsonl
    python -m unittest -v test_scoring.py

The oracle has 13/13 exact rows. The swapped fixture has 13/13 page-linked signed amount tokens but only 11/13 exact rows overall, 0/2 on the swapped page. These are constructed checks, not model outputs.

Optional PDF baseline (requires Poppler). Rebuild the four PDFs with the command below, then point this baseline at the generated pdfs folder. The supplied predictions and scores can be checked immediately, without PDFs:

    python native_lines.py regenerated/pdfs

The script prints JSONL and handles only this fixture's printed format. The included native-predictions.jsonl and native-results.json were obtained with Poppler 25.03.0: 10/13 exact rows, missing two scanned rows and the wrapped row. Save stdout as UTF-8 if you regenerate it, then run: python score.py labels.jsonl native-predictions.jsonl. This is a visual-line heuristic, not a result for all Poppler configurations or PDFs.

## Your parser

Export one UTF-8 JSON object per predicted row. Use visible statement and row IDs, one-based PDF page number, full English label, amount as a decimal string with the printed sign, and three-letter currency. Do not copy labels into predictions.

    {"document_id":"row-boundary","page_number":1,"statement_id":"FICT-A11","row_id":"X20","label":"Closing adjustments for this period","amount":"-12.70","currency":"EUR"}

- **Grounded row:** document, page, statement ID, row ID, full English label, signed value and currency must match after Unicode and whitespace normalization. A duplicate prediction key is ambiguous, even if one copy is right.
- **Amount token:** bag-of-values overlap for signed values in exported rows on the same document/page, ignoring labels, currency and statement IDs. This is not unrestricted raw OCR recall.
- The label_zh field is reference only. Chinese transcription, source-cell coordinates, and generalisation are not scored in v0.1.

## Rebuild

    python -m pip install -r requirements-generate.txt
    python make_fixtures.py --font /path/to/NotoSansCJK-Regular.ttc --face 3 --out regenerated

Use the Traditional Chinese Noto Sans CJK Regular face (face 3 in the Debian TTC used here; face 0 in a standalone OTF). The sample PDFs contain subsets, not separate font files. Hashes identify the exact preview files; a different font or library build can change PDF bytes. See THIRD_PARTY_NOTICES.txt.

## 中文说明

这是一组虚构的 PDF 文档解析评测：跨行标签、扫描正文配可复制页脚、数字正确但归错行、跨页不同账单误合并。评分同时检查金额和原页、账单、行、说明、币种是否对应，不把「金额找到」当「整行读对」。标准答案在 labels.jsonl，故意错行的输出在 swap-predictions.jsonl。第一版只评分英文说明。仅发布原创虚构数据，不包含任何公司或客户材料。

The benchmark is independent of the page-triage tool. The four PDFs can be rebuilt locally; Hugging Face distribution is pending and will be linked here once live.
