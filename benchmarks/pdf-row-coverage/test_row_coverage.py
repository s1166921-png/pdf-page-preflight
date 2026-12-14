from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import unittest

from row_coverage import check

def row(page, n, label, amount, currency="USD"):
    return {"source": [page, 1, n], "description": label, "currency": currency, "amount": str(amount)}

def proof():
    rows = [row(1, 2, "Platform fee", 40), row(1, 3, "Fee reversal", -40),
            row(1, 4, "Advertising", 100), row(2, 2, "Platform fee", 40),
            row(2, 3, "Fee reversal", -40), row(2, 4, "Handling", 5)]
    return {"page_count": 2, "pages": [1, 2], "raw": rows, "candidate": deepcopy(rows)}

def codes(data):
    return {i["code"] for i in check(data)["issues"]}

class Coverage(unittest.TestCase):
    def test_real_shape_same_total_missing_two(self):
        x = proof()
        x["candidate"] = x["candidate"][:3] + x["candidate"][-1:]
        r = check(x)
        self.assertEqual((r["status"], r["totals"]), ("review", {"USD": {"raw": "105", "candidate": "105"}}))
        self.assertEqual([i["source"] for i in r["issues"]], [[2, 1, 2], [2, 1, 3]])
    def test_equal_value_distinct_source_and_reordering(self):
        x = proof()
        x["candidate"].reverse()
        self.assertEqual(check(x)["status"], "match")
    def test_empty_page_explicitly_inspected_vs_missing(self):
        x = proof()
        x["page_count"] = 3
        self.assertEqual(codes(x), {"missing_page_evidence"})
        x["pages"].append(3)
        self.assertEqual(codes(x), set())
    def test_reused_origin_not_a_second_legal_transaction(self):
        x = proof()
        x["candidate"][3]["source"] = [1, 1, 2]
        self.assertEqual(codes(x), {"reused_source", "missing_row"})
    def test_untraceable_source_even_when_values_match(self):
        x = proof()
        x["candidate"][-1]["source"] = None
        self.assertEqual(codes(x), {"untraced_row", "missing_row"})
    def test_unknown_source(self):
        x = proof()
        x["candidate"][-1]["source"] = [2, 1, 6]
        self.assertEqual(codes(x), {"unknown_source", "missing_row"})
    def test_changed_payload(self):
        for key, value in {"description": "Other", "currency": "EUR", "amount": "-5"}.items():
            with self.subTest(key=key):
                x = proof()
                x["candidate"][-1][key] = value
                self.assertEqual(codes(x), {"changed_row"})
    def test_exact_decimal_not_float_and_format_equivalence(self):
        x = proof()
        x["raw"][0]["amount"] = "0.100"
        x["candidate"][0]["amount"] = "0.10"
        self.assertEqual(codes(x), set())
        x["candidate"][0]["amount"] = 0.1
        with self.assertRaises(ValueError):
            check(x)
    def test_bad_raw_inventory_rejected(self):
        x = proof()
        x["raw"].append(x["raw"][0])
        with self.assertRaises(ValueError):
            check(x)
    def test_no_money_from_outside_manifest(self):
        x = proof()
        x["pages"] = [1, 3]
        with self.assertRaises(ValueError):
            check(x)
    def test_all_empty_is_not_a_claim_of_ocr_completeness(self):
        x = {"page_count": 2, "pages": [1, 2], "raw": [], "candidate": []}
        self.assertEqual(check(x)["status"], "match")
        self.assertEqual(check(x)["raw_rows"], 0)
    def test_cli_exit_codes(self):
        script = str(Path(__file__).with_name("row_coverage.py"))
        x = proof()
        for data, code in [(x, 0), ({**x, "candidate": []}, 1), ({}, 2)]:
            p = subprocess.run([sys.executable, script, "-"], input=json.dumps(data), encoding="utf-8", capture_output=True)
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(isinstance(json.loads(p.stdout), dict), True)

if __name__ == "__main__":
    unittest.main()
