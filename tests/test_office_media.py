import tempfile
import unittest
import wave
from pathlib import Path

import av
from docx import Document
from openpyxl import load_workbook
from PIL import Image
import pikepdf

from myl_compressor.conversion import convert
from myl_compressor.engine import Cancelled, export
from myl_compressor.media_compression import compress_media, inspect_compression
from tests.test_audio import make_video


class OfficeMediaTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_text_and_scan(self):
        source = self.root / "sample.pdf"
        scan = self.root / "scan.pdf"
        Image.new("RGB", (60, 80), "red").save(scan)
        with pikepdf.Pdf.new() as pdf, pikepdf.open(scan) as image:
            page = pdf.add_blank_page()
            page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=pikepdf.Dictionary(
                Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica)))
            page.Contents = pdf.make_stream(b"BT /F1 12 Tf 50 700 Td (Product) Tj 150 0 Td (=1+2) Tj ET")
            pdf.pages.extend(image.pages)
            pdf.save(source)
        for kind in ("Word (.docx)", "Excel (.xlsx)"):
            result = convert(source, Path(source.name), self.root, kind, lambda: False)
            path = result.save(self.root)
            if path.suffix == ".docx":
                doc = Document(path)
                self.assertIn("Product", doc.paragraphs[0].text)
                self.assertEqual(len(doc.inline_shapes), 1)
            else:
                book = load_workbook(path)
                self.assertEqual(book["1"]["A1"].value, "Product")
                self.assertEqual(book["1"]["B1"].value, "=1+2")
                self.assertEqual(book["1"]["B1"].data_type, "s")
                self.assertEqual(len(book["2"]._images), 1)
                book.close()

    def test_smaller_and_decodable(self):
        for name in ("sound.wav", "movie.mp4"):
            with self.subTest(name=name):
                source = self.root / name
                if name.endswith("wav"):
                    with wave.open(str(source), "wb") as track:
                        track.setparams((1, 2, 44100, 0, "NONE", ""))
                        track.writeframes(bytes(88200))
                else:
                    make_video(source)
                stamp = inspect_compression(source)
                with self.assertRaises(Cancelled):
                    compress_media(source, Path(name), self.root, 30, lambda: True)
                result = compress_media(source, Path(name), self.root, 30, lambda: False)
                saved = export(result, self.root, Path(name))
                self.assertEqual(stamp, inspect_compression(source))
                self.assertLess(saved.stat().st_size, stamp[0])
                with av.open(str(saved)) as media:
                    types = {type(frame) for frame in media.decode()}
                    self.assertIn(av.AudioFrame, types)
                    if name.endswith("mp4"):
                        self.assertIn(av.VideoFrame, types)
