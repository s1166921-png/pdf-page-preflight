"""Run the native PDF baseline and capture a verifiable, offline run receipt."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from native_lines import EXPECTED_PAGES
from score import load, score

SOURCE = "https://huggingface.co/datasets/yzc666/pdf-row-grounding-mini-benchmark"
REVISION = "39ac64e1e937e49892db99ca2d80dd65aeafc9cf"
REFERENCE = {
    "labels.jsonl": "fb473ca176f0cbae1a8f4b0307fc369dd4a84c3038f2549476e63d0224796a0e",
    "row-boundary.pdf": "b3f006e9d4cce3d3fd2c815b0f5f2df51bd14679a93863f882bee83cd0944c08",
    "scan-with-footer.pdf": "dd182976510f3992d45d81e4225bba1595118252305e4a10d4f8ac2dc1b5a787",
    "statement-boundary.pdf": "8933767a8e545ba6911555ae03e57eeff83413db18a5015e7f9866f5c4622bc0",
    "swap-control.pdf": "d29f5d26511c0aaa96758c94121536aed204fae13363eac1cab269e611e9b9ce",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(folder, labels, *, local=False):
    names = {p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"}
    if names != set(EXPECTED_PAGES):
        raise ValueError(f"PDF set mismatch: missing={sorted(EXPECTED_PAGES.keys() - names)}; "
                         f"unexpected={sorted(names - EXPECTED_PAGES.keys())}")
    here = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix="pdf-row-receipt-") as tmp:
        # Score and extract the exact bytes we hash, not a second read from the source.
        staged = Path(tmp)
        hashes = {}
        for name, source in [("labels.jsonl", labels), *((name, folder / name) for name in sorted(names))]:
            data = source.read_bytes()
            hashes[name] = sha(data)
            (staged / name).write_bytes(data)
        mismatches = sorted(name for name in REFERENCE if REFERENCE[name] != hashes[name])
        if mismatches and not local:
            raise ValueError("pinned corpus SHA-256 mismatch: " + ", ".join(mismatches) +
                             "; use --local only for an intentionally different input corpus")
        expected = load(staged / "labels.jsonl")
        v = subprocess.run(["pdftotext", "-v"], check=True, capture_output=True, text=True)
        version = (v.stderr or v.stdout).splitlines()[0]
        command = [sys.executable, "-E", "-X", "utf8", str(here / "native_lines.py"), str(staged)]
        t = perf_counter()
        p = subprocess.run(command, check=True, capture_output=True)
        elapsed = perf_counter() - t
        pred_file = staged / "predictions.jsonl"
        pred_file.write_bytes(p.stdout)
        predictions = load(pred_file)
        result = score(expected, predictions)
    counts = Counter((p["document_id"], p["page_number"]) for p in predictions)
    return {
        "schema": "pdf-row-grounding-receipt/1",
        "reference": {"dataset": SOURCE, "revision": REVISION},
        "corpus_identity": "different-from-reference" if mismatches else "pinned",
        "mismatched_reference_files": mismatches,
        "input_sha256": hashes,
        "program_sha256": {n: sha((here / n).read_bytes())
                           for n in ("run_receipt.py", "native_lines.py", "score.py")},
        "engine": version,
        "python": platform.python_version(),
        "adapter_command": "python -E -X utf8 native_lines.py <staged-directory>",
        "timing": {
            "wall_seconds": round(elapsed, 6),
            "scope": "native adapter subprocess including Poppler and JSONL emission; excludes staging and scoring",
        },
        "pages": [
            {"file": f, "page": n, "status": "processed" if counts[(Path(f).stem, n)] else "processed_zero",
             "emitted_rows": counts[(Path(f).stem, n)]}
            for f, total in EXPECTED_PAGES.items() for n in range(1, total + 1)
        ],
        "prediction_stdout_sha256": sha(p.stdout),
        "predictions_jsonl": p.stdout.decode("utf-8"),
        "score": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_folder", type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--local", action="store_true", help="allow different bytes and mark them as such")
    args = parser.parse_args()
    try:
        receipt = run(args.pdf_folder, args.labels, local=args.local)
    except subprocess.CalledProcessError as exc:
        parser.error(f"engine/adapter failed ({exc.returncode}): {exc.stderr.decode('utf-8', 'replace') if isinstance(exc.stderr, bytes) else exc.stderr}")
    except (OSError, ValueError, IndexError) as exc:
        parser.error(str(exc))
    print(json.dumps(receipt, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
