import json
from pathlib import Path
import re
from lxml import html

root = Path(__file__).resolve().parent
files = {"row-boundary": 2, "scan-with-footer": 1, "statement-boundary": 2, "swap-control": 1}
header = re.compile(r"^Statement:\s+([A-Z0-9-]+)\s+Currency:\s+([A-Z]{3})$")
amount_header = re.compile(r"^Amount \(([A-Z]{3})\)$")
pages = {(key, n) for key, count in files.items() for n in range(1, count + 1)}
assert {p.name for p in (root / "raw").glob("*.json")} == {f"{key}-p{n}.json" for key, n in pages}
predictions = []
for key, n in sorted(pages):
    path = root / "raw" / f"{key}-p{n}.json"
    page = json.loads(path.read_text(encoding="utf-8"))
    page = page.get("res", page)
    assert page["page_index"] + 1 == n and page["page_count"] == files[key]
    assert Path(page["input_path"]).stem == key
    assert page["model_settings"]["use_layout_deform"] is False
    blocks = page["parsing_res_list"]
    matches = {m.groups() for b in blocks if (m := header.fullmatch(b["block_content"].strip()))}
    table_count, count_before = 0, len(predictions)
    assert len(matches) == 1, (key, n, matches)
    statement, currency = matches.pop()
    for b in blocks:
        if b["block_label"] != "table":
            continue
        table_count += 1
        table = html.fromstring(b["block_content"])
        rows = [[re.sub(r"\s+", " ", td.text_content()).strip()
                 for td in tr.xpath("./td|./th")] for tr in table.xpath(".//tr")]
        assert rows and len(rows[0]) == 4 and rows[0][:2] == ["Row", "Description"], (key, n, rows)
        h = amount_header.fullmatch(rows[0][3])
        assert h and h.group(1) == currency, (key, n, rows[0], currency)
        for row in rows[1:]:
            assert len(row) == 4, (key, n, row)
            row_id, label, _, amount = row
            predictions.append(dict(document_id=key, page_number=n, statement_id=statement,
                                    row_id=row_id, label=label, amount=amount, currency=currency))
    print(key, n, statement, currency, f"{table_count} table(s)", f"{len(predictions)-count_before} rows")
(root / "full-predictions.jsonl").write_text(
    "".join(json.dumps(r, ensure_ascii=False)+"\n" for r in predictions), encoding="utf-8"
)
