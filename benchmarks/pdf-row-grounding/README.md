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

From this folder, run the [side-by-side control](quick_check.py) with Python 3.10+. It needs no PDFs, OCR models, packages, or network.

```sh
python quick_check.py
```

Both runs find all 13 signed amount tokens. Swapping two amounts drops exact rows from 13 to 11; the output tells you which rows failed. To inspect the full JSON reports or run the tests:

    python score.py labels.jsonl oracle.jsonl
    python score.py labels.jsonl swap-predictions.jsonl
    python -m unittest -v test_scoring.py

The oracle has 13/13 exact rows. The swapped fixture has 13/13 page-linked signed amount tokens but only 11/13 exact rows overall, 0/2 on the swapped page. These are constructed checks, not model outputs.

Optional PDF baseline (requires Poppler). Rebuild the four PDFs with the command below, then point this baseline at the generated pdfs folder. The supplied predictions and scores can be checked immediately, without PDFs:

    python -c "from pathlib import Path; import subprocess, sys; Path('native-local.jsonl').write_bytes(subprocess.check_output([sys.executable, '-E', '-X', 'utf8', 'native_lines.py', 'regenerated/pdfs']))"
    python score.py labels.jsonl native-local.jsonl

Use a folder with exactly the four fixture PDFs. The runner checks their names and the six expected page boundaries before writing any predictions. It reports processed pages and emitted rows per PDF on stderr. The scanned fixture is processed even when it emits zero rows. Missing or extra PDFs, extraction errors, and page-count mismatches stop the run with exit code 2. The scorer still accepts an empty prediction file from a completed run.

This writes UTF-8 without a byte order mark (BOM) and leaves the included predictions untouched. Avoid redirecting the runner with `>` in Windows PowerShell 5.1, where it writes UTF-16LE; `-Encoding UTF8` adds a BOM. The included `native-predictions.jsonl` and `native-results.json` were obtained with Poppler 25.03.0: 10/13 exact rows, missing two scanned rows and the wrapped row. The optional adapter looks for ASCII signed amounts in this fixture's printed format; it is not a general Poppler or PDF extraction result.

## Verify a native baseline run

Use [the public files at the pinned dataset revision](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark/tree/39ac64e1e937e49892db99ca2d80dd65aeafc9cf). Download the four PDFs to one local folder and the original Hub `labels.jsonl` to the path you pass via `--labels`. With Poppler available:

```sh
python run_receipt.py pinned-pdfs --labels pinned-pdfs/labels.jsonl
```

The JSON receipt records input SHA-256 values, the engine and adapter fingerprints, every page's emitted-row count, the exact predictions and their fingerprint, and the score. A scanned page processed without a recognized row is `processed_zero`, not a missing page. On the pinned corpus, Poppler 25.03.0 returned 10/13 exact rows. Replacing the one-page scanned PDF with a same-name blank preserved the score in a test but failed the default SHA-256 check before extraction. For regenerated files, explicitly pass `--local`; any differing originals or labels are identified in the result. Exit 0 means a receipt was generated, not that the score passed or the files are guaranteed to be authentic outside this reference corpus. The receipt is not signed.

本地运行，不上传文件。默认核对四个 PDF 和标注的字节指纹；同名同页数也不能冒充固定原件。再生成样本可用 `--local`，报告会标记实际有差异的文件。校验原件和记录运行结果不等于账务审核。

## Engine comparison

[See the pinned Poppler vs PaddleOCR-VL 1.8 run](engine-comparison/README.md): exact rows and complete PDFs by fixture, saved predictions, and reproduction steps.

## Selective OCR

[Reproduce the same-size bitmap and vector-outline controls](selective-ocr/README.md). They expose missing amounts, stale signs, and the risk of overwriting correct native text with OCR. Separate from the fixed 13-row benchmark.

## Source crop checks

[Reproduce the wrong-page and clipped-sign controls](source-crop/README.md). Two amount-only images can be identical even when the pages belong to different currencies. This evidence check is separate from the 13-row score.

## Signed PDF revisions

[Reproduce a one-character sign reversal and same-file replay across books](signed-revision/README.md). A near-identical page can reverse a signed amount; the same bytes can also be valid input for a separate book.

## Your parser

Export one UTF-8 JSON object per predicted row. Use visible statement and row IDs, one-based PDF page number, full English label, amount as a decimal string with the printed sign, and three-letter currency. Do not copy labels into predictions. Sign presence and polarity must match: `−12.70` and `-12.70` normalize to the same value, but unsigned `12.70` is not equivalent to either signed form.

    {"document_id":"row-boundary","page_number":1,"statement_id":"FICT-A11","row_id":"X20","label":"Closing adjustments for this period","amount":"-12.70","currency":"EUR"}

- **Grounded row:** document, page, statement ID, row ID, full English label, signed value and currency must match after Unicode and whitespace normalization. A duplicate prediction key is ambiguous, even if one copy is right.
- **Amount token:** bag-of-values overlap for signed values in exported rows on the same document/page, ignoring labels, currency and statement IDs. This is not unrestricted raw OCR recall.
- The label_zh field is reference only. Chinese transcription, source-cell coordinates, and generalisation are not scored in v0.1.

An exit code of 0 means the scorer produced a valid report, not that all rows matched. Check `grounded_rows` and `findings`; a perfect run has no false positives or false negatives.

## Rebuild

    python -m pip install -r requirements-generate.txt
    python make_fixtures.py --font /path/to/NotoSansCJK-Regular.ttc --face 3 --out regenerated

Use the Traditional Chinese Noto Sans CJK Regular face (face 3 in the Debian TTC used here; face 0 in a standalone OTF). The sample PDFs contain subsets, not separate font files. Hashes identify the exact preview files; a different font or library build can change PDF bytes. See THIRD_PARTY_NOTICES.txt.

## 中文说明

这是一组虚构的 PDF 文档解析评测：跨行标签、扫描正文配可复制页脚、数字正确但归错行、跨页不同账单误合并。评分同时检查金额和原页、账单、行、说明、币种是否对应，不把「金额找到」当「整行读对」。标准答案在 labels.jsonl，故意错行的输出在 swap-predictions.jsonl。第一版只评分英文说明。仅发布原创虚构数据，不包含任何公司或客户材料。

评分退出码 0 只代表报告生成成功，是否全对请看 `grounded_rows` 与 `findings`。金额应保留正负号，等价的 Unicode 负号可归一化，但不能省略符号。用 Windows PowerShell 5.1 复现时，直接运行上面的 Python 命令保存无 BOM 的 UTF-8；不要用 `>` 转存。

The benchmark is independent of the page-triage tool. Download the four original PDFs, labels, and checksums from the [Hugging Face dataset](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark) ([v0.1 files](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark/tree/39ac64e1e937e49892db99ca2d80dd65aeafc9cf)), or rebuild the PDFs locally. The Hub labels use root-level PDF paths; the scoring fields are unchanged.

可从 [Hugging Face 数据集](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark) 下载样例、标注与校验清单，也可以按上面的命令在本地重建 PDF。
