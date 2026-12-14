"""Compare a frozen transaction inventory with a derived table; no PDF reading or ledger writes."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
import json
import re
import sys
from pathlib import Path

AMOUNT = re.compile(r"[+-]?[0-9]{1,24}(?:\.[0-9]{1,8})?")
CURRENCY = re.compile(r"[A-Z]{3}")

def _integers(values, n=None):
    return isinstance(values, list) and (n is None or len(values) == n) and all(
        type(v) is int and v > 0 for v in values
    )

def _rows(data, key):
    rows = data.get(key)
    if not isinstance(rows, list):
        raise ValueError(f"{key} must be a list")
    for index, row in enumerate(rows, 1):
        prefix = f"{key}[{index}]"
        if not isinstance(row, dict):
            raise ValueError(f"{prefix} must be an object")
        source = row.get("source")
        if source is None:
            if key == "raw":
                raise ValueError(f"{prefix} lacks a physical source")
        elif not _integers(source, 3):
            raise ValueError(f"{prefix} source must be [page, block, row] (1-based)")
        description, currency, amount = (row.get(k) for k in ("description", "currency", "amount"))
        if not isinstance(description, str) or not description.strip():
            raise ValueError(f"{prefix} description must be nonempty text")
        if not isinstance(currency, str) or not CURRENCY.fullmatch(currency):
            raise ValueError(f"{prefix} currency must be three uppercase ASCII letters")
        if not isinstance(amount, str) or not AMOUNT.fullmatch(amount):
            raise ValueError(f"{prefix} amount must be a fixed-point decimal string (at most 24+8 digits)")
        yield (tuple(source) if source else None, (description, currency, Decimal(amount)))

def _fmt(number):
    return format(number, "f").rstrip("0").rstrip(".") if number % 1 else str(int(number))

def check(data):
    if not isinstance(data, dict):
        raise ValueError("input must be an object")
    count, pages = data.get("page_count"), data.get("pages")
    if type(count) is not int or not 1 <= count <= 100_000:
        raise ValueError("page_count must be an integer from 1 through 100000")
    if not _integers(pages) or any(p > count for p in pages) or len(set(pages)) != len(pages):
        raise ValueError("pages must contain distinct 1-based physical pages in the declared range")
    observed = set(pages)
    raw = {}
    for source, fields in _rows(data, "raw"):
        if source in raw or source[0] not in observed:
            raise ValueError("raw source is repeated or not in the inspected page list")
        raw[source] = fields
    candidate = list(_rows(data, "candidate"))
    issues = [{"code": "missing_page_evidence", "page": p}
              for p in range(1, count + 1) if p not in observed]
    uses = Counter()
    for index, (source, fields) in enumerate(candidate, 1):
        if source is None:
            issues.append({"code": "untraced_row", "candidate_row": index})
            continue
        uses[source] += 1
        ref = {"source": list(source), "candidate_row": index}
        if uses[source] > 1:
            issues.append({"code": "reused_source", **ref})
        if source not in raw:
            issues.append({"code": "unknown_source", **ref})
            continue
        changed = [name for name, a, b in zip(("description", "currency", "amount"), raw[source], fields) if a != b]
        if changed:
            issues.append({"code": "changed_row", **ref, "fields": changed})
    issues.extend({"code": "missing_row", "source": list(source)} for source in sorted(raw) if not uses[source])
    with localcontext() as ctx:
        ctx.prec = 64
        totals_raw, totals_candidate = defaultdict(Decimal), defaultdict(Decimal)
        for _, currency, amount in raw.values():
            totals_raw[currency] += amount
        for _, (_, currency, amount) in candidate:
            totals_candidate[currency] += amount
        totals = {c: {"raw": _fmt(totals_raw[c]), "candidate": _fmt(totals_candidate[c])}
                  for c in sorted(totals_raw.keys() | totals_candidate.keys())}
    return {"status": "review" if issues else "match", "raw_rows": len(raw), "candidate_rows": len(candidate),
            "totals": totals, "issues": issues}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON file, or - for standard input")
    args = parser.parse_args()
    try:
        text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        report = check(json.loads(text))
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "invalid_input", "error": str(error)}))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["issues"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
