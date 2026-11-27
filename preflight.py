"""Read-only, page-level PDF text and image preflight."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path
import sys

import pypdfium2 as pdfium
import pypdfium2.raw as raw


def fraction(bounds, page_box):
    x0, y0, x1, y1 = bounds
    px0, py0, px1, py1 = page_box
    area = (px1 - px0) * (py1 - py0)
    if area <= 0 or not all(map(math.isfinite, (*bounds, *page_box))):
        raise ValueError("invalid PDF page or image bounds")
    return max(0, min(x1, px1) - max(x0, px0)) * max(0, min(y1, py1) - max(y0, py0)) / area


def inspect_page(page, number, threshold):
    box = page.get_bbox()
    with closing(page.get_textpage()) as text_page:
        char_count = sum(c.isalnum() for c in text_page.get_text_bounded())
    image_count = nested = 0
    largest = 0.0
    for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
        image_count += 1
        if obj.level:
            nested += 1
        else:
            largest = max(largest, fraction(obj.get_bounds(), box))
    if not char_count:
        status = "image_only_candidate" if image_count else "no_text_review"
    elif largest >= threshold:
        status = "mixed_review"
    elif nested:
        status = "nested_image_review"
    else:
        status = "text_present"

    return dict(page=number, status=status, alphanumeric_chars=char_count,
                image_objects=image_count, nested_images=nested,
                largest_top_level_image_fraction=round(largest, 6))


def inspect_pdf(path, threshold):
    with pdfium.PdfDocument(path) as pdf:
        if not len(pdf):
            raise ValueError("empty PDF")
        pages = []
        for n in range(len(pdf)):
            with closing(pdf[n]) as page:
                pages.append(inspect_page(page, n + 1, threshold))
    return dict(schema_version=1, page_count=len(pages), image_threshold=threshold,
                review_pages=[p["page"] for p in pages if p["status"] != "text_present"], pages=pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--image-threshold", type=float, default=0.5,
                        help="flag a top-level image covering at least this fraction (default: 0.5)")
    args = parser.parse_args()
    if not 0 < args.image_threshold <= 1:
        parser.error("--image-threshold must be in (0, 1]")
    try:
        report = inspect_pdf(args.pdf, args.image_threshold)
    except (pdfium.PdfiumError, OSError, ValueError):
        print("Cannot inspect PDF. Check that it is readable, valid and does not require a password.",
              file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(bool(report["review_pages"]))


if __name__ == "__main__":
    sys.exit(main())
