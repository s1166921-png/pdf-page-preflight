import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class ReleaseBoundaryTest(unittest.TestCase):
    def test_observed_sign_and_public_scorer(self):
        with tempfile.TemporaryDirectory() as dest:
            result = subprocess.run(
                [sys.executable, str(HERE / "probe.py"), dest],
                capture_output=True, text=True, check=True,
            )
            data = json.loads(result.stdout)
            self.assertEqual(data["extracted"], ["+8.50", "-8.50"])
            self.assertFalse(data["same_pdf_bytes"])
            self.assertTrue(data["same_coarse_fingerprint"])
            self.assertGreater(data["changed_pixels"], 0)
            self.assertLess(data["changed_pixels"] / data["page_pixels"], 0.001)
            self.assertEqual(data["amount_only_fresh_token_tp"], 1)
            self.assertEqual(data["fresh_exact_tp"], 1)
            self.assertEqual(data["stale_exact_tp"], 0)
            self.assertEqual(data["wrong_statement_exact_tp"], 0)
            self.assertEqual(data["wrong_statement_amount_token_tp"], 1)
            self.assertEqual(data["scope_gate"], ["no_op", "separate_scope", "read_back", "review_revision"])


if __name__ == "__main__":
    unittest.main()
