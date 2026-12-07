import importlib.metadata
import json
from pathlib import Path
import sys
import time

import torch
from paddleocr import PaddleOCRVL

work = Path(__file__).resolve().parent
inputs = Path(sys.argv[1])
out = work / "raw"
out.mkdir(exist_ok=True)
torch.set_num_threads(4)
torch.set_num_interop_threads(1)
print({p: importlib.metadata.version(p) for p in ("paddleocr", "paddlex", "transformers", "torch")}, flush=True)
print("INITIALIZE", flush=True)
pipeline = PaddleOCRVL(
    pipeline_version="v1.8", device="cpu", engine="transformers",
    layout_detection_model_dir=sys.argv[2],
    vl_rec_model_dir=sys.argv[3],
    use_layout_detection=True, use_layout_deform=False,
    use_doc_orientation_classify=False, use_doc_unwarping=False, use_queues=False,
)
print("INITIALIZED", flush=True)
files = {"row-boundary": 2, "scan-with-footer": 1, "statement-boundary": 2, "swap-control": 1}
assert {p.stem for p in inputs.glob("*.pdf")} == set(files)
for key, expected in files.items():
    start = time.monotonic()
    pages = 0
    for n, result in enumerate(pipeline.predict(str(inputs / (key + ".pdf")), use_layout_deform=False), 1):
        result.save_to_json(save_path=str(out / f"{key}-p{n}.json"))
        result.save_to_markdown(save_path=str(out / f"{key}-p{n}.md"))
        pages += 1
        print("PAGE", key, n, round(time.monotonic()-start,2), flush=True)
    assert pages == expected, (key, pages, expected)
    print("COMPLETED", key, pages, flush=True)
