import tempfile
import unittest
from pathlib import Path

import pikepdf
from PIL import Image
from pillow_heif import from_pillow
from PySide6.QtCore import QLocale

from myl_compressor.analysis import inspect_file
from myl_compressor.conversion import convert
from myl_compressor.i18n import CATALOGS, LANGUAGES, default_language


class WorkflowTests(unittest.TestCase):
    def test_heic_to_jpeg_and_png_with_local_decoder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "Fotoğraf.HEIC"
            from_pillow(Image.new("RGB", (64, 48), (30, 160, 210))).save(source, quality=90)
            before = source.read_bytes()
            self.assertEqual(inspect_file(source)[0], len(before))
            for kind, suffix in (("JPEG", ".jpg"), ("PNG", ".png")):
                with self.subTest(format=kind):
                    scratch = root / kind
                    scratch.mkdir()
                    result = convert(source, Path(source.name), scratch, kind, lambda: False)
                    output = result.save(root / "out")
                    self.assertEqual(output.suffix, suffix)
                    with Image.open(output) as image:
                        self.assertEqual(image.format, kind)
                        self.assertEqual(image.size, (64, 48))
            self.assertEqual(source.read_bytes(), before)

    def test_header_analysis_needs_no_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.png"
            path.write_bytes(b"\x89PNG\r\n\x1a\n")
            self.assertEqual(inspect_file(path)[0], 8)

    def test_conversion_only_reduces_size_when_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "sample.png"
            Image.new("RGB", (1000, 1000), "blue").save(source)
            sizes = {}
            for reduction in (None, 0, 20):
                with self.subTest(reduction=reduction):
                    scratch = root / str(reduction)
                    scratch.mkdir()
                    result = convert(source, Path(source.name), scratch, "BMP", lambda: False, reduction=reduction)
                    output = result.save(root / "out")
                    sizes[reduction] = output.stat().st_size
                    self.assertEqual(result.size, sizes[reduction])
                    if reduction is None:
                        with Image.open(output) as image:
                            self.assertEqual(image.size, (1000, 1000))
            self.assertGreater(sizes[None], 1_000_000)
            self.assertLess(sizes[0], 1_000_000)
            self.assertGreater(sizes[20], 1_000_000)
            self.assertLessEqual(sizes[20], sizes[None] * .8)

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
