"""Fixture-specific Poppler baseline: require each stable row ID and amount on one printed line."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

EXPECTED_PAGES = {
    "row-boundary.pdf": 2,
    "scan-with-footer.pdf": 1,
    "statement-boundary.pdf": 2,
    "swap-control.pdf": 1,
}
HEADER = re.compile(r"Statement:\s+([A-Z0-9-]+)\s+Currency:\s+([A-Z]{3})")
ROW = re.compile(r"^\s*([A-Z][0-9]{2})\s{2,}(.*?)\s{2,}.+?\s{2,}([+-][0-9]+\.[0-9]{2})\s*$")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_folder", type=Path)
    folder = parser.parse_args().pdf_folder
    if not folder.is_dir():
        parser.error(f"not a PDF folder: {folder}")
    found = {path.name for path in folder.iterdir()
             if path.is_file() and path.suffix.lower() == ".pdf"}
    missing = sorted(EXPECTED_PAGES.keys() - found)
    unexpected = sorted(found - EXPECTED_PAGES.keys())
    if missing or unexpected:
        problems = []
        if missing:
            problems.append("missing PDFs: " + ", ".join(missing))
        if unexpected:
            problems.append("unexpected PDFs: " + ", ".join(unexpected))
        parser.error("; ".join(problems))

    predictions = []
    for filename, expected_pages in EXPECTED_PAGES.items():
        file = folder / filename
        try:
            proc = subprocess.run(
                ["pdftotext", "-enc", "UTF-8", "-layout", str(file), "-"],
                check=True, encoding="utf-8", capture_output=True,
            )
        except subprocess.CalledProcessError as err:
            parser.error(f"{filename}: pdftotext failed ({err.returncode}): {err.stderr.strip()}")
        except (OSError, UnicodeError) as err:
            parser.error(f"{filename}: {err}")
        # Without -nopgbrk Poppler terminates even empty extracted pages with form feeds.
        pages = proc.stdout.split("\f")
        if pages[-1] or len(pages) - 1 != expected_pages:
            parser.error(f"{filename}: expected {expected_pages} page breaks, got {len(pages) - 1}")
        count_before = len(predictions)
        for page_no, page in enumerate(pages[:-1], 1):
            header = HEADER.search(page)
            if not header:
                continue
            statement, currency = header.groups()
            for line in page.splitlines():
                match = ROW.match(line)
                if match:
                    key, label, amount = match.groups()
                    predictions.append(dict(document_id=file.stem, page_number=page_no,
                                            statement_id=statement, row_id=key, label=label,
                                            amount=amount, currency=currency))
        print(f"{filename}: processed {expected_pages} page(s), emitted "
              f"{len(predictions) - count_before} row(s)", file=sys.stderr)

    # Do not write a partial JSONL stream if a later PDF fails setup or extraction.
    for prediction in predictions:
        print(json.dumps(prediction, ensure_ascii=False))


if __name__ == "__main__":
    main()
