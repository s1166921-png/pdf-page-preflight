"""Print the v0.1 control results in one command, without OCR or a network."""
from pathlib import Path

from score import load, score


def main():
    root = Path(__file__).resolve().parent
    expected = load(root / "labels.jsonl")
    print("Control        Signed amount tokens   Exact rows")
    for label, name in (("Unchanged", "oracle.jsonl"), ("Swapped rows", "swap-predictions.jsonl")):
        report = score(expected, load(root / name))
        amounts = report["amount_tokens_on_page"]["true_positive"]
        rows = report["grounded_rows"]["true_positive"]
        print(f"{label:<14} {amounts}/{len(expected):<20} {rows}/{len(expected)}")
        for finding in report["findings"]:
            print(f"  {finding['document_id']} page {finding['page_number']}, "
                  f"{finding['row_id']}: {finding['reason']}")
    print("Constructed predictions, not OCR output or an accounting approval.")


if __name__ == "__main__":
    main()
