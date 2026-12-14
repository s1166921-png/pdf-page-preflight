# PDF Page Preflight · PDF 扫描页预检

**第一页能复制文字，不代表后面的账单页也能读出来。** 这个离线工具逐页检查 PDF 的文字和图片信号，告诉你哪些页应优先送 OCR 或人工复核。不上传文件、不输出提取到的原文、不改原 PDF。

| [虚构示例 PDF](examples/demo.pdf) | 预检结果 |
| --- | --- |
| 1：可搜索文本 + 小图 | 有文字信号，未触发当前规则 |
| 2：整页扫描图 | 只有图片信号，建议 OCR |
| 3：大幅扫描图 + 可复制页脚 | 混合页，建议复核；不能只凭页脚判断账单已读到 |
| 4：空白页 | 无文字信号，需确认是空白还是其他无法提取的内容 |

## 试用 / Quick start

Tested on Python 3.12. Windows: replace `python` with `py -3` if needed.

```sh
git clone https://github.com/s1166921-png/pdf-page-preflight.git
cd pdf-page-preflight
python -m pip install -r requirements.txt
python preflight.py examples/demo.pdf
```

预期 / Expected: `"review_pages": [2, 3, 4]` (formatted across multiple lines in JSON).

退出码 / Exit codes: `0` 未触发复核 / no flags; `1` 需要复核，仍输出 JSON / review flags with JSON; `2` 输入或参数错误 / input or argument error.

- `mixed_review`：有文字信号，同时顶层图片边界框合计覆盖可见页面的 50% 或更多（重叠区域只算一次）。可用 `--image-threshold 0.35` 调整。
- `image_only_candidate`：没有提取到字母或数字，但发现图片对象；并不能证明整页都是扫描图。
- `nested_image_review`：有文字但发现嵌在表单对象中的图片，无法按顶层几何规则评估。
- `no_text_review`：没有字母数字或图片信号；可能是空白页、向量描边或文本无法提取。不能据此认定无交易。
- `text_present`：有文字信号，当前规则未标记；**不代表表格或交易已完整提取**。

例如，两张各占 42% 的扫描图：不重叠时合计约 84%，默认标记复核；完全重叠时仍只算约 42%。JSON 的 `top_level_image_union_fraction` 是边界框合计覆盖率，`largest_top_level_image_fraction` 仍是单张最大覆盖率。

不做 OCR、不读取账户、不生成凭证。图片边界框只作粗略估计，不精确考虑遮挡或任意裁剪路径；覆盖不足的小图或内容绘制方式特殊的页面可能漏报，大型装饰图片可能误报。不支持需要密码才能打开的 PDF。请勿把真实业务文件或报告贴到公开 Issue。

## 研究样例 / Research benchmark

[PDF Row Grounding Mini-Benchmark](benchmarks/pdf-row-grounding) 检查金额是否归到正确行。可直接复现：金额全部命中时，结果仍可能错行。独立评测，不是 PDF 预检器的输出。

[PDF Row Coverage](benchmarks/pdf-row-coverage) 核对跨页前后的原始行：虚构账单合计仍是 105 美元，但明细从 6 行变 4 行。可离线复现。

## English

Offline page-level screening for PDF extraction workflows. It reports page numbers, character counts, and image signals without emitting extracted content or modifying the input. Raster image bounds that cover enough of the page (including tiles), together with searchable text, trigger review; a text signal does not establish complete extraction. This is a heuristic, not OCR or table validation. It uses the locally installed [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) backend. Open only PDFs you trust.

Tests and optional synthetic PDF regeneration:

```sh
python -m pip install -r requirements-dev.txt
python -m unittest -v
python -m examples.make_demo examples/demo.pdf
```

Related: [Voucher Preflight](https://github.com/s1166921-png/voucher-preflight) checks already-prepared journal-entry CSVs before import. Neither tool writes to a ledger.

[MIT](LICENSE)
