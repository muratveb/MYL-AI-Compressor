import tempfile
import unittest
from pathlib import Path

import pikepdf
from PIL import Image
from PySide6.QtCore import QLocale

from myl_compressor.analysis import inspect_file
from myl_compressor.conversion import convert
from myl_compressor.i18n import CATALOGS, LANGUAGES, default_language


class WorkflowTests(unittest.TestCase):
    def test_header_analysis_needs_no_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.png"
            path.write_bytes(b"\x89PNG\r\n\x1a\n")
            self.assertEqual(inspect_file(path)[0], 8)

    def test_pdf_to_jpeg_exports_every_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.pdf"
            with pikepdf.Pdf.new() as pdf:
                pdf.add_blank_page()
                pdf.add_blank_page()
                pdf.save(source)
            scratch = root / "scratch"
            scratch.mkdir()
            result = convert(source, Path("source.pdf"), scratch, "JPEG", lambda: False)
            self.assertEqual(len(result.files), 2)
            result.save(root / "out")
            paths = sorted((root / "out").glob("*.jpg"))
            self.assertEqual(len(paths), 2)
            self.assertTrue(all(path.stat().st_size < 1_000_000 for path in paths))

    def test_image_to_pdf_preserves_all_tiff_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "scan.tiff"
            Image.new("RGB", (120, 100), "blue").save(
                source, save_all=True, append_images=[Image.new("RGB", (120, 100), "red")]
            )
            scratch = root / "scratch"
            scratch.mkdir()
            result = convert(source, Path("scan.tiff"), scratch, "PDF", lambda: False)
            with pikepdf.Pdf.open(result.prepared) as pdf:
                self.assertEqual(len(pdf.pages), 2)

    def test_thirty_languages_and_system_locale(self):
        self.assertEqual(len(LANGUAGES), 30)
        self.assertEqual(set(CATALOGS) | {"en", "tr"}, set(LANGUAGES))
        self.assertEqual(default_language(locale=QLocale("de_DE")), "de")
        self.assertEqual(default_language(locale=QLocale("ja_JP")), "ja")
        self.assertEqual(default_language(locale=QLocale("zu_ZA")), "en")
