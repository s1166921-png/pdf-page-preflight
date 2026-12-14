"""Verify sanitized recorded OCR outputs against the known synthetic fixture."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree
import json
from row_coverage import check

HERE = Path(__file__).parent
fixture = json.loads((HERE / "examples/same-total-missing-rows.json").read_text())

def blocks(stage):
    for page in (1, 2):
        data = json.loads((HERE / "evidence" / f"{stage}-{page}.json").read_text())
        assert data["page_index"] == page - 1 and data["page_count"] == 2
        for index, block in enumerate(data["parsing_res_list"], 1):
            if block["block_label"] == "table":
                yield page, index, block

def transactions(items):
    for page, index, block in items:
        if not block["block_content"]:
            continue
        for row, tr in enumerate(ElementTree.fromstring(block["block_content"]).iter("tr"), 1):
            label, amount = ("".join(cell.itertext()).strip() for cell in tr)
            if (label, amount) != ("Description", "USD"):
                yield [page,index,row], label, Decimal(amount)

raw = list(transactions(blocks("raw")))
merged_blocks = list(blocks("merged"))
merged = list(transactions(merged_blocks))
assert raw == [(r["source"],r["description"],Decimal(r["amount"])) for r in fixture["raw"]]
assert Counter((d,a) for _,d,a in merged) == Counter((r["description"],Decimal(r["amount"])) for r in fixture["candidate"])
assert [(p,b["global_block_id"],b["global_group_id"],not b["block_content"]) for p,_,b in merged_blocks] == [
    (1,1,1,False),(2,2,1,True)]
result = check(fixture)
assert (result["status"],result["raw_rows"],result["candidate_rows"],result["totals"]) == (
    "review",6,4,{"USD":{"raw":"105","candidate":"105"}})
assert [x["source"] for x in result["issues"]] == [[2,1,2],[2,1,3]]
print("Recorded basic merge: 6 -> 4 transaction rows, both USD 105; missing page 2 / block 1 / rows 2 and 3.")
