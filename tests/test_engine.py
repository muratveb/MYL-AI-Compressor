import hashlib
import random
import tempfile
import unittest
from pathlib import Path

import pikepdf
import pypdfium2 as pdfium
from PIL import Image

from myl_compressor.engine import LIMIT, Cancelled, JobError, export, overwrite, prepare, target_size


class CompressionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.scratch = self.root / "scratch"
        self.scratch.mkdir()

    def noise(self, mode="RGB", size=(1450, 1100)):
        channels = len(mode)
        pixels = random.Random(59).randbytes(size[0] * size[1] * channels)
        return Image.frombytes(mode, size, pixels)

    def test_decimal_limit_and_slider(self):
        self.assertEqual(target_size(1_000_000, 0), LIMIT)
        self.assertEqual(target_size(1_000_000, 50), 500_000)
        self.assertEqual(target_size(50_000, 40), 30_000)

    def test_jpeg_preview_equals_export_and_preserves_source(self):
        source = self.root / "Tarama çığ.jpg"
        self.noise().save(source, quality=99)
        digest = hashlib.sha256(source.read_bytes()).digest()
        normal = prepare(source, self.scratch, 0, True)
        self.assertLess(normal.size, 1_000_000)
        smaller_scratch = self.root / "smaller"
        smaller_scratch.mkdir()
        small = prepare(source, smaller_scratch, 90, True)
        self.assertLessEqual(small.size, small.target)
        self.assertLess(small.size, normal.size)
        folder = self.root / "out"
        output = export(small, folder, Path("Alt klasör") / source.name)
        collision = export(small, folder, Path("Alt klasör") / source.name)
        self.assertNotEqual(output, collision)
        self.assertEqual(output.stat().st_size, small.size)
        self.assertEqual(output.read_bytes(), small.prepared.read_bytes())
        with Image.open(output) as opened:
            opened.load()
            self.assertEqual(opened.format, "JPEG")
        self.assertEqual(hashlib.sha256(source.read_bytes()).digest(), digest)
        source.write_bytes(b"source changed")
        with self.assertRaises(JobError):
            export(small, folder, Path(source.name))

    def test_png_keeps_transparency(self):
        source = self.root / "alpha.png"
        self.noise("RGBA").save(source)
        result = prepare(source, self.scratch, 0, False)
        self.assertLess(result.size, 1_000_000)
        with Image.open(result.prepared) as output:
            self.assertTrue(output.has_transparency_data)
            output.load()

    def test_webp_encoder_accepts_its_method_option(self):
        source = self.root / "color.webp"
        self.noise(size=(640, 480)).save(source, quality=95, method=4)
        result = prepare(source, self.scratch, 40, False)
        self.assertLessEqual(result.size, result.target)
        with Image.open(result.prepared) as output:
            self.assertEqual(output.format, "WEBP")
            output.load()

    def test_multipage_tiff_keeps_all_pages(self):
        source = self.root / "scans.tiff"
        images = [Image.new("RGB", (900, 700), color) for color in ("white", "blue", "green")]
        images[0].save(source, save_all=True, append_images=images[1:])
        result = prepare(source, self.scratch, 0, False)
        with Image.open(result.prepared) as opened:
            self.assertEqual(opened.n_frames, 3)
            opened.seek(1)
            self.assertEqual(opened.getpixel((0, 0)), (0, 0, 255))

    def test_cancellation_and_invalid_file(self):
        source = self.root / "broken.png"
        source.write_bytes(b"invalid")
        with self.assertRaises(Cancelled):
            prepare(source, self.scratch, 0, False, lambda: True)
        with self.assertRaises(JobError):
            prepare(source, self.scratch, 0, False)

    def test_overwrite_writes_the_verified_candidate_and_refuses_a_stale_source(self):
        source = self.root / "Tarama ç.jpg"
        self.noise().save(source, quality=99)
        result = prepare(source, self.scratch, 0, False)
        expected = result.prepared.read_bytes()
        self.assertTrue(overwrite(result))
        self.assertEqual(source.read_bytes(), expected)
        self.assertEqual(source.stat().st_size, result.size)
        source.write_bytes(b"new content")
        with self.assertRaises(JobError):
            overwrite(result)
        self.assertEqual(source.read_bytes(), b"new content")
        self.assertEqual(list(self.root.glob(".myl-*")), [])

    def test_overwrite_skips_original_copy(self):
        source = self.root / "small.png"
        Image.new("RGB", (20, 20), "white").save(source)
        result = prepare(source, self.scratch, 0, True)
        self.assertFalse(overwrite(result))
        self.assertEqual(source.read_bytes(), result.prepared.read_bytes())

    def test_pdf_lossless_preserves_page_count(self):
        source = self.root / "scanned.pdf"
        with pikepdf.Pdf.new() as document:
            for _ in range(3):
                page = document.add_blank_page()
                page.obj["/Contents"] = document.make_stream(b"q Q\n" * 100_000)
            document.save(source, compress_streams=False)
        result = prepare(source, self.scratch, 0, True)
        self.assertEqual(result.method, "Kayıpsız PDF")
        with pikepdf.Pdf.open(result.prepared) as document:
            self.assertEqual(len(document.pages), 3)

    def test_pdf_recompresses_images_and_keeps_searchable_text(self):
        source = self.root / "scan_plus_text.pdf"
        with pikepdf.Pdf.new() as document:
            page = document.add_blank_page()
            picture = document.make_stream(self.noise().tobytes())
            for key, value in (
                ("/Subtype", pikepdf.Name.Image), ("/Type", pikepdf.Name.XObject),
                ("/ColorSpace", pikepdf.Name.DeviceRGB), ("/BitsPerComponent", 8),
                ("/Width", 1450), ("/Height", 1100),
            ):
                picture[key] = value
            font = pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1,
                                      BaseFont=pikepdf.Name.Helvetica)
            page.obj["/Resources"] = pikepdf.Dictionary(
                Font=pikepdf.Dictionary(F0=font), XObject=pikepdf.Dictionary(Im0=picture),
            )
            page.obj["/Contents"] = document.make_stream(
                b"q 500 0 0 360 30 100 cm /Im0 Do Q BT /F0 14 Tf 30 600 Td (Sample text) Tj ET"
            )
            document.save(source)
        result = prepare(source, self.scratch, 0, True)
        self.assertIn("metin korunur", result.method)
        self.assertLess(result.size, 1_000_000)
        with pdfium.PdfDocument(result.prepared) as document:
            page = document[0]
            text = page.get_textpage()
            try:
                self.assertIn("Sample text", text.get_text_bounded())
            finally:
                text.close()
                page.close()

    def test_pdf_advanced_raster_keeps_page_sizes(self):
        source = self.root / "advanced.pdf"
        with pikepdf.Pdf.new() as document:
            for width, height in ((400, 600), (700, 500)):
                page = document.add_blank_page(page_size=(width, height))
                page.obj["/Contents"] = document.make_stream(b"0 0 1 rg 20 20 60 90 re f")
            document.Root["/MYLTestData"] = document.make_stream(random.Random(13).randbytes(1_100_000))
            document.save(source)
        with self.assertRaises(JobError):
            prepare(source, self.scratch, 0, False)
        result = prepare(source, self.scratch, 0, True)
        self.assertIn("İleri PDF", result.method)
        with pdfium.PdfDocument(result.prepared) as document:
            self.assertEqual([document[index].get_size() for index in range(len(document))],
                             [(400, 600), (700, 500)])

    def test_signed_pdf_is_not_rewritten(self):
        source = self.root / "signed-fixture.pdf"
        with pikepdf.Pdf.new() as document:
            document.add_blank_page()
            document.Root["/Perms"] = pikepdf.Dictionary(DocMDP=pikepdf.Dictionary(Type=pikepdf.Name.Sig))
            document.Root["/MYLTestData"] = document.make_stream(random.Random(11).randbytes(1_100_000))
            document.save(source)
        with self.assertRaisesRegex(JobError, "imzasını korumak"):
            prepare(source, self.scratch, 0, True)


if __name__ == "__main__":
    unittest.main()
