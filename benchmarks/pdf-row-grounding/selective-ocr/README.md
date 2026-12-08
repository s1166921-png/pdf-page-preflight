# Selective OCR: same-size images, invisible text, and missing signs

A small, separate experiment using original fictional statements. It does not change the parent benchmark, train a model, or validate a production ledger. Two controlled layouts make it possible to see why OCR should be used as independent evidence, not as a replacement for all native text.

## Results

**Same-size bitmap trial.** A bitmap covered 0.289% of the page in each of three specimens. A toy page-area rule (0.50%) called OCR for none. An any-image rule called OCR for all three. The fixed, registered amount-slot rule skipped the known header logo and routed both in-slot bitmaps.

| Bitmap case | Native R41 | Original slot OCR | Disposition |
| --- | --- | --- | --- |
| Header logo | +1250.00 | Not run | Native candidate |
| Raster amount | missing | +1250.00 | OCR candidate |
| Raster over old text | -1250.00 | +1250.00 | Conflict for review |
| Blank slot, no bitmap | missing | missing | Unresolved |
| Unknown fixture form | +1250.00 | Not run | Scope review |

**Outline trial.** All four pages contain zero bitmap images. Below is a fixed-slot comparison, not a general-purpose vector routing implementation. The vector-only page and the invisible-text page render to identical PNG bytes.

| Outline case | Native R41 | PyMuPDF 1.26.6 partial OCR R41 | Untouched raster crop OCR R41 |
| --- | --- | --- | --- |
| Native amount with decorative vector marks | +72.40 | +72.40 | +724 (incorrect) |
| Outlined glyphs | missing | missing | +72.40 |
| Outlined glyphs plus invisible native text | -72.40 | -72.40 | +72.40 |
| Visible digits, clipped-off sign | missing | missing | 72.40 (unsigned; review) |

Poppler native extraction independently reproduced the omissions and stale sign. The known R52 native control was preserved. The stock 1.26.6 partial OCR column describes only this runtime; [1.27.2 changed partial OCR](https://github.com/pymupdf/PyMuPDF/blob/1.27.2/src/utils.py#L337-L423) and was not run. Neither native text, OCR nor agreement by itself demonstrates page completeness or authorizes posting. Keep conflicting candidates and revisit the actual page. In particular, never add a plus sign to the clipped case.

### Reproduce locally

Tested on Linux with Python 3, Poppler 25.03.0, Tesseract 5.5.0 with English data, DejaVu Sans Mono, and the pinned Python packages below. Optional research dependencies are separate from the parent CLI. No API calls, model downloads or uploads are made by the scripts. The PDF files, crops and JSON are generated locally, not shipped. PyMuPDF has its own licensing terms.

```sh
python -m pip install 'reportlab==4.4.9' 'pillow==13.0.0' 'PyMuPDF==1.26.6' 'fonttools==4.61.1'
here="$PWD" # Run from the selective-ocr directory.
work="$(mktemp -d)"
cd "$work"
export TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata # Adjust for your system.
python "$here/bitmap_probe.py"
python "$here/outline_probe.py"
```

Override `DEJAVU_MONO_FONT` if your font is installed elsewhere. See `results.json`, `font-results.json`, and the generated crops for the separate candidates. Results can vary with engines, fonts and settings. Timings in raw output are not comparable performance measurements.

**中文速览：** 同样大小的图片，放在页眉是装饰，放在金额栏可能是唯一证据。样例中局部 OCR 补回漏读、暴露了旧文本层的错号，但也读坏了原本正确的一笔。用上面的命令可在本地生成全部虚构样例并重跑。未知版式、缺失正负号、两路冲突都不能静默通过。
