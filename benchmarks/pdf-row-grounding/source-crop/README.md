# A correct amount can have the wrong source crop

In this original fictional two-page statement, R20 is printed as **+8.50** on both pages. The first is **FICT-D11/USD**; the second is **FICT-D12/EUR**. The two amount-only crop PNGs are byte-identical. The wrong-page box has 1.000 coordinate IoU with the right box, yet is not valid evidence for the EUR row.

| Crop supplied for page 2 | Visible amount(s) | Evidence check |
| --- | --- | --- |
| Page 2, correct box | +8.50 | grounded |
| Page 1, identical box | +8.50 | wrong_source_page |
| Page 2, clipped plus | 8.50 | sign_not_covered |
| Page 2, expanded over neighboring row | −8.50 and +8.50 | neighbor_included |
| Joined table gives page set, not cell page | Not rendered | unresolved |

These are deliberate contrast cases for inspecting the source evidence, not five mistakes emitted by an OCR engine. The row value under test does not change. The parent benchmark's original 13 rows and scorer also do not change.

## Reproduce locally

Download [statement-boundary.pdf from the pinned Hugging Face revision](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark/resolve/39ac64e1e937e49892db99ca2d80dd65aeafc9cf/statement-boundary.pdf). Run from this folder. Tested on Python 3.12 with PyMuPDF 1.26.6; use an isolated environment.

    python -m pip install PyMuPDF==1.26.6
    python probe.py statement-boundary.pdf crops

The probe checks the input hash before reading, uses physical page numbers and top-left PDF points, writes four crop PNGs plus both page headers, and prints JSON. Open `exact.png` and `wrong-page.png`, then compare `page-1-context.png` with `page-2-context.png`. The sign-clipped crop has 0.7692 IoU here; that is a fixture result, not a threshold. The pixel identity was checked in the pinned renderer. No file is uploaded. [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html) applies separately to the dependency.

Optional: read both raw Docling parser pages before any joining.

    python -m pip install docling-parse==7.28.0 docling-core==2.109.0
    python probe.py statement-boundary.pdf crops --docling-parser

The raw parser returned the same signed amount and bounding box on both pages, with the correct separate page identities and headers. Its bottom-left coordinates are normalized for this unrotated fixture; the two engines do not have identical vertical glyph bounds. This run did **not** invoke the Docling table model or reproduce its full joining pipeline. [Docling Core #410](https://github.com/docling-project/docling-core/issues/410) documents the multi-page cell provenance need; [PR #467](https://github.com/docling-project/docling-core/pull/467) is the related proposal. [Table Transformer's GriTS](https://github.com/microsoft/table-transformer#grits) is a reference for reporting content and location separately, not a substitute for signed amount review.

For this fixture, carry the PDF fingerprint, physical page and explicit coordinate frame with the box before combining pages. Include statement and currency context in the review. Missing page provenance is unresolved, not a reason to borrow the first page. No production data, OCR, accounting rules, or ledger writes are involved.

## 中文速览

两页都写着 +8.50，截图完全一样，但一页是美元、另一页是欧元。只核对金额或截图重叠率，发现不了串页。把 PDF 放在脚本同目录，按上面的两条命令复现。凭证复核要保留原件指纹、物理页码、坐标、账单号、币种及正负号。这是独立的虚构样例实验，不改变原有评分，也不代表已接入账套。
