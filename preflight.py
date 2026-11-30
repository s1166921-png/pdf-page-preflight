"""Read-only, page-level PDF text and image preflight."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path
import sys

import pypdfium2 as pdfium
import pypdfium2.raw as raw


def clip_box(bounds, page_box):
    if not all(map(math.isfinite, (*bounds, *page_box))):
        raise ValueError("invalid PDF page or image bounds")
    x0, y0, x1, y1 = bounds
    px0, py0, px1, py1 = page_box
    left, bottom, right, top = max(x0, px0), max(y0, py0), min(x1, px1), min(y1, py1)
    if left < right and bottom < top:
        return left, bottom, right, top
    return None


def union_area(rectangles):
    """Sweep x coordinates, tracking the covered length of compressed y intervals."""
    if not rectangles:
        return 0.0
    ys = sorted({y for _, y0, _, y1 in rectangles for y in (y0, y1)})
    indices = {y: i for i, y in enumerate(ys)}
    events = sorted((x, delta, indices[y0], indices[y1])
                    for x0, y0, x1, y1 in rectangles for x, delta in ((x0, 1), (x1, -1)))
    counts = [0] * (4 * len(ys))
    covered = [0.0] * len(counts)

    def update(node, lo, hi, start, end, delta):
        if start <= lo and hi <= end:
            counts[node] += delta
        else:
            mid = (lo + hi) // 2
            if start < mid:
                update(2 * node, lo, mid, start, end, delta)
            if end > mid:
                update(2 * node + 1, mid, hi, start, end, delta)
        if counts[node]:
            covered[node] = ys[hi] - ys[lo]
        elif hi - lo == 1:
            covered[node] = 0.0
        else:
            covered[node] = covered[2 * node] + covered[2 * node + 1]

    area, previous_x = 0.0, events[0][0]
    for x, delta, start, end in events:
        area += (x - previous_x) * covered[1]
        update(1, 0, len(ys) - 1, start, end, delta)
        previous_x = x
    return area


def inspect_page(page, number, threshold):
    box = page.get_bbox()
    with closing(page.get_textpage()) as text_page:
        char_count = sum(c.isalnum() for c in text_page.get_text_bounded())
    px0, py0, px1, py1 = box
    page_area = (px1 - px0) * (py1 - py0)
    if not all(map(math.isfinite, (*box, page_area))) or px1 <= px0 or py1 <= py0 or page_area <= 0:
        raise ValueError("invalid PDF page bounds")
    image_count = nested = 0
    rectangles = set()
    for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
        image_count += 1
        if obj.level:
            nested += 1
        else:
            clipped = clip_box(obj.get_bounds(), box)
            if clipped is not None:
                rectangles.add(clipped)
    largest = max(((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in rectangles), default=0.0) / page_area
    union = min(1.0, max(largest, union_area(rectangles) / page_area))
    if not char_count:
        status = "image_only_candidate" if image_count else "no_text_review"
    elif union >= threshold:
        status = "mixed_review"
    elif nested:
        status = "nested_image_review"
    else:
        status = "text_present"

    return dict(page=number, status=status, alphanumeric_chars=char_count,
                image_objects=image_count, nested_images=nested,
                largest_top_level_image_fraction=round(largest, 6),
                top_level_image_union_fraction=round(union, 6))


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
                        help="flag combined top-level image bounds covering at least this fraction (default: 0.5)")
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
