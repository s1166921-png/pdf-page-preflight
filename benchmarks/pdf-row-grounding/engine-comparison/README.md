# Fixed-input comparison: native PDF text vs PaddleOCR-VL 1.8

**Four fictional PDFs, six pages, 13 labeled rows.** Both pipelines processed all six pages; both used fixture-specific adapters and produced zero false-positive rows.

| Case | Poppler 25.03.0 (no OCR) | PaddleOCR-VL 1.8 (CPU) |
| --- | ---: | ---: |
| Wrapped and separate rows | 4/5 | 5/5 |
| Scanned body, selectable footer | 0/2 | 2/2 |
| Swap-control input PDF | 2/2 | 2/2 |
| Separate statements with repeated row IDs | 4/4 | 4/4 |
| **Exact rows** | **10/13** | **13/13** |
| **Complete PDFs** | **2/4** | **4/4** |

All ten previously exact rows stayed exact. Paddle recovered wrapped X20 and scanned S10/S20. The native adapter requires a same-line label and amount, so its wrapped-row miss is a pipeline/adapter result, not an inherent limit of Poppler. The deliberately swapped JSONL in the parent benchmark is a **separate constructed control**, not output from either engine.

### Rescore the saved predictions without installing OCR

Run from this directory with Python 3.10+. Use the [pinned HF labels and four PDFs](https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark/tree/39ac64e1e937e49892db99ca2d80dd65aeafc9cf):

```sh
python ../score.py /path/to/pinned-pdfs/labels.jsonl full-predictions.jsonl
python ../score.py /path/to/pinned-pdfs/labels.jsonl ../native-predictions.jsonl
```

[Run manifest](run-manifest.json) includes input SHA-256, program/output fingerprints and per-page counts. The [saved score](paddle-score.json) contains the full Paddle metrics.

### Repeat the engine run

Download the pinned model directories separately: [PP-DocLayoutV4 weights](https://huggingface.co/PaddlePaddle/PP-DocLayoutV4_safetensors/tree/129c3f7aa406953441d56d443ac6883733d69f24) and [PaddleOCR-VL-1.8 weights](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8/tree/983c886b09feb23cacd10955df3e4aadef5ebcab). Both model repos declare Apache-2.0; no weights are bundled. See [PaddleOCR's setup guide](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PaddleOCR-VL/PaddleOCR-VL-1.8.html) for the Transformers pipeline. Run environment: Linux x86_64, Python 3.12, PaddleOCR/PaddleX 3.8.0, Transformers 5.25.0, Torch 2.8.0+cpu with four intra-op threads and lxml for the adapter. A standalone fresh install has not been verified.

Verify inputs first using the parent native receipt (nonzero means stop). Run Paddle locally after staging the weights; the commands below write raw artifacts and overwrite the prediction file in this directory, so use a fresh checkout:

```sh
python ../run_receipt.py /path/to/pinned-pdfs --labels /path/to/pinned-pdfs/labels.jsonl
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True \
  python run_full.py /path/to/pinned-pdfs /path/to/layout-weights /path/to/vl-weights
python read_full.py
python ../score.py /path/to/pinned-pdfs/labels.jsonl full-predictions.jsonl
```

The `model.safetensors` SHA-256 values used were `93a2f6c7a0bdfe5c1d362d8494f042529fe62418967adeaa9126450a48cc38ee` (layout) and `f81de9c1db9fa5efcc0e7b330ae139303293706c071bbaeea2b0e8cd21c66b61` (recognition). No orientation correction, unwarping, layout deformation, or cross-page restructuring was used. The measured Paddle run took 81.48 seconds for prediction plus raw JSON/Markdown writing across the four PDFs, excluding setup, adaptation and scoring. This is not a comparable speed ratio or a performance guarantee.

**Limits:** results are evidence for these synthetic inputs only, not general OCR accuracy or readiness for ledger posting. The captured Paddle output has table-level boxes, not exact cell coordinates. A useful next test is whether selective OCR recovers misses without breaking rows already extracted correctly.

**中文摘要：** 同一批虚构原件下，Paddle 补回一笔跨行记录和两笔扫描记录，原本正确的十笔没有退步。结果只说明这四份样本，不能当作真实账单准确率或自动入账依据。
