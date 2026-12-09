"""Replay signed financial review anchors on the frozen fictional statement."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import fitz

PIN = "8933767a8e545ba6911555ae03e57eeff83413db18a5015e7f9866f5c4622bc0"


def matches(page, token):
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            chars = [c for span in line["spans"] for c in span["chars"]]
            if "".join(c["c"] for c in chars).strip() == token:
                rect = fitz.Rect()
                for char in chars:
                    rect |= fitz.Rect(char["bbox"])
                yield rect, fitz.Rect(chars[0]["bbox"])


def probe(pdf, out):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PIN:
        raise ValueError("Wrong fixture bytes")
    out.mkdir(parents=True, exist_ok=True)
    with fitz.open(pdf) as doc:
        assert doc.page_count == 2
        p1, p2 = doc[0], doc[1]
        assert p1.rotation == p2.rotation == 0 and p1.rect == p2.rect
        assert {"FICT-D11", "USD"} <= {w[4] for w in p1.get_text("words")}
        assert {"FICT-D12", "EUR"} <= {w[4] for w in p2.get_text("words")}
        (target, sign), = matches(p2, "+8.50")
        (neighbor, _), = matches(p2, "-8.50")
        (p1target, _), = matches(p1, "+8.50")
        assert target == p1target
        clipped = fitz.Rect(sign.x1, target.y0, target.x1, target.y1)
        too_tall = fitz.Rect(target.x0, neighbor.y0, target.x1, target.y1)
        cases = [
            ("exact", 2, target, "grounded"),
            ("wrong-page", 1, target, "wrong_source_page"),
            ("clipped-sign", 2, clipped, "sign_not_covered"),
            ("neighbor", 2, too_tall, "neighbor_included"),
            ("page-set-only", None, target, "unresolved"),
        ]
        # Context is separate from the local amount crop. Same crop pixels are
        # compatible with different page headers and currencies.
        for number, page in enumerate((p1, p2), 1):
            page.get_pixmap(clip=fitz.Rect(42, 77, 255, 101),
                            matrix=fitz.Matrix(4, 4)).save(out / f"page-{number}-context.png")
        assert (out/"page-1-context.png").read_bytes() != (out/"page-2-context.png").read_bytes()
        results = []
        for name, source_page, box, expected in cases:
            hits_neighbor = (box & neighbor).get_area() > 0
            check = ("unresolved" if source_page is None else
                     "wrong_source_page" if source_page != 2 else
                     "sign_not_covered" if not box.contains(sign) else
                     "target_not_covered" if not box.contains(target) else
                     "neighbor_included" if hits_neighbor else "grounded")
            if source_page is not None:
                doc[source_page-1].get_pixmap(clip=box, matrix=fitz.Matrix(4, 4)).save(out / f"{name}.png")
            assert check == expected, (name, check)
            overlap = (box & target).get_area()
            results.append(dict(case=name, signed_row_value="+8.50", source_page=source_page,
                                iou=round(overlap / (box.get_area()+target.get_area()-overlap), 4),
                                frame="physical page, top-left, PDF points, unrotated",
                                fixture_sha256=PIN, box=list(box), evidence=check))
        assert (out/"exact.png").read_bytes() == (out/"wrong-page.png").read_bytes()
    return results


def native_parser(pdf):
    """Optional comparison only; this does not run Docling table joining."""
    from docling_parse.pdf_parser import DoclingPdfParser

    doc = DoclingPdfParser().load(pdf)
    native = []
    for physical_page, statement, currency in ((1, "FICT-D11", "USD"),
                                                 (2, "FICT-D12", "EUR")):
        raw = doc.get_page(physical_page)
        assert {statement, currency} <= {w.text for w in raw.word_cells}
        amount, = [w for w in raw.word_cells if w.text == "+8.50"]
        sign, = [w for w in raw.char_cells if w.text == "+"]
        def top_left(item):
            b = item.rect.to_bounding_box()
            assert b.coord_origin.value == "BOTTOMLEFT"
            return [round(x, 3) for x in (b.l, 792 - b.t, b.r, 792 - b.b)]
        native.append(dict(physical_page=physical_page, statement=statement,
                           currency=currency, amount=amount.text,
                           amount_box=top_left(amount), sign_box=top_left(sign)))
    assert native[0]["amount_box"] == native[1]["amount_box"]
    return native


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("pdf", type=Path)
    args.add_argument("output_dir", type=Path)
    args.add_argument("--docling-parser", action="store_true")
    params = args.parse_args()
    report = {"crop_checks": probe(params.pdf, params.output_dir)}
    if params.docling_parser:
        report["docling_raw_pages"] = native_parser(params.pdf)
    print(json.dumps(report, indent=2))
