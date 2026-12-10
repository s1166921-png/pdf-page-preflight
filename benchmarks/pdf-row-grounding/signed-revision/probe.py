"""Synthetic revision and replay controls. No network, OCR or posting."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image, ImageChops
from reportlab.pdfgen.canvas import Canvas

SCORER = Path(__file__).resolve().parents[1] / "score.py"


def make_pdf(path, signed_amount):
    pdf = Canvas(str(path), pagesize=(600, 800), invariant=1)
    pdf.setTitle("Fictional statement revision control")
    pdf.setFont("Courier", 14)
    pdf.drawString(50, 735, "FICTIONAL - NOT A FINANCIAL DOCUMENT")
    pdf.drawString(50, 705, "Statement FICT-Z12 | Currency EUR")
    pdf.line(50, 674, 550, 674)
    pdf.drawString(50, 651, "Row   Description")
    pdf.drawString(414, 651, "Amount")
    pdf.drawString(50, 613, "R20   Adjustment")
    pdf.drawString(414, 613, signed_amount)
    pdf.line(50, 593, 550, 593)
    pdf.save()


def read_row(path):
    output = subprocess.check_output(
        ["pdftotext", "-layout", str(path), "-"], encoding="utf-8"
    )
    statement, currency = re.search(
        r"Statement (FICT-[A-Z]\d+) \| Currency ([A-Z]{3})", output
    ).groups()
    row, label, amount = re.search(
        r"^(R\d+)\s+([A-Za-z]+)\s+([+-]\d+\.\d{2})\s*$", output, re.M
    ).groups()
    return dict(document_id="revision-control", page_number=1,
                statement_id=statement, row_id=row, label=label,
                amount=amount, currency=currency)


def render(path):
    data = subprocess.check_output(["pdftoppm", "-gray", "-r", "72",
                                    "-singlefile", str(path)])
    from io import BytesIO
    with Image.open(BytesIO(data)) as image:
        return image.copy()


def fingerprint(image):
    small = image.resize((8, 8), Image.Resampling.BOX)
    values = list(small.tobytes())
    total = sum(values)
    return tuple(pixel * 64 < total for pixel in values)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(folder, name, expected, predicted):
    def write(name, row):
        p = folder / (name + ".jsonl")
        p.write_text(json.dumps(row) + "\n", encoding="utf-8")
        return str(p)
    return json.loads(subprocess.check_output(
        [sys.executable, str(SCORER), write("expected", expected),
         write(name, predicted)], text=True
    ))


def replay_example(scope, prior_scope, pdf_hash, prior_hash, prior_verified):
    """One known-identity toy example; no persisted ledger or authority."""
    if scope != prior_scope:
        return "separate_scope"
    if pdf_hash != prior_hash:
        return "review_revision"
    return "no_op" if prior_verified else "read_back"


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    old, new = (folder / f"{name}.pdf" for name in ("before", "after"))
    make_pdf(old, "+8.50")
    make_pdf(new, "-8.50")
    old_row, fresh_row = read_row(old), read_row(new)
    old_img, new_img = render(old), render(new)
    delta = ImageChops.difference(old_img, new_img)
    bbox = delta.getbbox()
    old_hash, new_hash = digest(old), digest(new)
    # Independent test oracle: the intended visible row in the revised file.
    expected = dict(document_id="revision-control", page_number=1,
                    statement_id="FICT-Z12", row_id="R20", label="Adjustment",
                    amount="-8.50", currency="EUR")
    fresh = score(folder, "fresh", expected, fresh_row)
    stale = score(folder, "stale", expected, old_row)
    wrong = score(folder, "wrong-statement", expected,
                  dict(fresh_row, statement_id="FICT-Y12"))
    def tp(report, key="grounded_rows"):
        return report[key]["true_positive"]
    a = ("FICT-BOOK-A", "2026-11", "EUR", "map-v1")
    b = ("FICT-BOOK-B", *a[1:])
    return {
        "extracted": [row["amount"] for row in (old_row, fresh_row)],
        "pdf_sha256": [old_hash, new_hash],
        "same_pdf_bytes": old_hash == new_hash,
        "page_pixels": old_img.width * old_img.height,
        "changed_pixels": sum(delta.histogram()[1:]),
        "changed_pixels_box_exclusive": bbox,
        "same_coarse_fingerprint": fingerprint(old_img) == fingerprint(new_img),
        "amount_only_fresh_token_tp": tp(fresh, "amount_tokens_on_page"),
        "fresh_exact_tp": tp(fresh),
        "stale_exact_tp": tp(stale),
        "wrong_statement_exact_tp": tp(wrong),
        "wrong_statement_amount_token_tp": tp(wrong, "amount_tokens_on_page"),
        "scope_gate": [
            replay_example(a, a, old_hash, old_hash, True),
            replay_example(b, a, old_hash, old_hash, True),
            replay_example(a, a, old_hash, old_hash, False),
            replay_example(a, a, new_hash, old_hash, True),
        ],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path, help="Use an empty scratch folder")
    args = cli.parse_args()
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        cli.error("output must be a new or empty directory")
    print(json.dumps(run(args.output), indent=2))
