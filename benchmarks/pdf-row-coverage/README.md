# PDF row coverage · 跨页明细预检

**The totals agree, but two transactions disappeared.** A fictional two-page
statement has six transaction rows. PaddleOCR-VL-1.8 read all six; PaddleX
3.8.0's **basic** table merge treated page 2's leading +40 and −40 body rows
as part of its repeated header prefix. Only four transaction rows survived;
both totals are USD 105. The newer document-level path was not tested.

## Try it (Python 3.10+, no packages)

From this directory:

```sh
python row_coverage.py examples/same-total-missing-rows.json
python row_coverage.py examples/normal-join.json
python -m unittest -v
```

The first command reports `review` (exit 1), with two `missing_row` issues
at source page 2, block 1, table rows 2 and 3. The second returns `match`
(exit 0), including two equal-looking fee transactions with distinct origins.
Exit 2 means malformed input. `examples/unknown-origin.json` demonstrates that
equal values do not prove a match when lineage is absent.

## Input and limits

One input describes one PDF. `page_count` is its independently supplied
physical page count. `pages` lists the inspected physical pages, including
explicitly inspected empty pages. `raw` is a frozen list of **transaction**
rows before table restructuring; classifying headers, carry-forwards and
other non-transactions is upstream. `candidate` is the transaction view to
verify. Every row has a text `description`, a three-letter uppercase
`currency`, a fixed-point signed decimal string `amount`, and `source`:
`[page, block, row]` (1-based, original extraction coordinates). If the
candidate has no explicit provenance, use `null`; do not backfill by amount
or text similarity. Output is local JSON; it includes totals and coordinates.

The checker permits reordering, not silent merges, repeated use of one
source, unmapped rows, missing pages, or row mutations. It compares exact
description/currency and decimal value. `match` means agreement with the
**provided** evidence, not proof that OCR was complete, that the statement
is correct, or that entries are ready to post. It never deduplicates rows,
generates vouchers, or writes to an accounting system.

## Evidence

- `evidence/` contains the recorded raw and merged table blocks from the
  fictional PDF; paths and irrelevant metadata are removed. `make_pdf.py`
  regenerates the two pages with optional ReportLab; external OCR weights
  are not required to verify the saved outputs.
- The published comparison input is manually annotated for this controlled
  fixture. In particular, the surviving Handling row is known to be from
  page 2 because the fixture was generated, not because its merged block
  carried row-level provenance.
- `python verify_evidence.py` independently verifies the fixture's 6→4
  result and the USD 105 totals without rerunning OCR.
- [PaddleX 3.8.0 basic merge implementation](https://github.com/PaddlePaddle/PaddleX/blob/v3.8.0/paddlex/inference/pipelines/layout_parsing/merge_table.py) ·
  [Synthetic datasets on Hugging Face](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark)

无网络、无公司数据。合并表用于阅读，入账前以原始页和行号核对明细。
