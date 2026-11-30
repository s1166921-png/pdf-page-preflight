import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.pdfgen.canvas import Canvas

from examples.make_demo import make_demo


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name) / "input.pdf"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(Path(__file__).with_name("preflight.py")), str(self.file), *args],
            check=False, capture_output=True, text=True, timeout=10,
        )

    def test_mixed_file_flags_scan_even_when_searchable_footer_exists(self):
        make_demo(self.file)
        before = self.file.read_bytes()
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["page_count"], 4)
        self.assertEqual([p["page"] for p in report["pages"]], [1, 2, 3, 4])
        self.assertEqual([p["status"] for p in report["pages"]],
                         ["text_present", "image_only_candidate", "mixed_review", "no_text_review"])
        self.assertNotIn("12.34", result.stdout)
        self.assertNotIn("Fictional", result.stdout)
        self.assertEqual(before, self.file.read_bytes())

    def test_text_only_page_does_not_require_review(self):
        pdf = Canvas(str(self.file))
        pdf.drawString(10, 10, "Fictional control line")
        pdf.save()
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["pages"][0]["status"], "text_present")

    def test_invalid_file_is_error_not_clean_report(self):
        self.file.write_text("not a PDF", encoding="utf-8")
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_password_required_is_an_input_error(self):
        pdf = Canvas(str(self.file), encrypt=StandardEncryption("demo-password"))
        pdf.drawString(10, 10, "Fictional control")
        pdf.save()
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_nested_image_is_not_treated_as_clean_when_bounds_are_uncertain(self):
        from PIL import Image
        from reportlab.lib.utils import ImageReader
        pdf = Canvas(str(self.file))
        pdf.beginForm("RasterForm")
        pdf.drawImage(ImageReader(Image.new("RGB", (16, 16), "black")), 0, 0, 500, 700)
        pdf.endForm()
        pdf.doForm("RasterForm")
        pdf.drawString(10, 10, "Fictional searchable footer")
        pdf.save()
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["pages"][0]["status"], "nested_image_review")

    def test_disjoint_tiles_flag_review_without_double_counting_overlaps(self):
        from PIL import Image
        from reportlab.lib.utils import ImageReader
        pdf = Canvas(str(self.file), pagesize=(360, 480))
        tile = ImageReader(Image.new("RGB", (16, 16), "black"))
        for second_y in (228, 28):
            pdf.drawImage(tile, 0, 28, 360, 200)
            pdf.drawImage(tile, 0, second_y, 360, 200)
            pdf.drawString(34, 12, "Fictional searchable footer")
            pdf.showPage()
        pdf.save()
        result = self.run_cli()
        report = json.loads(result.stdout)
        self.assertEqual([p["status"] for p in report["pages"]],
                         ["mixed_review", "text_present"])
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(report["review_pages"], [1])
        for page, expected in zip(report["pages"], (0.833333, 0.416667)):
            self.assertAlmostEqual(page["largest_top_level_image_fraction"], 0.416667)
            self.assertAlmostEqual(page["top_level_image_union_fraction"], expected)

    def test_invalid_threshold_cannot_disable_scan_detection(self):
        make_demo(self.file)
        for value in ("0", "1.1", "nan", "inf"):
            with self.subTest(value=value):
                result = self.run_cli("--image-threshold", value)
                self.assertEqual(result.returncode, 2)
