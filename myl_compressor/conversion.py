"""Convert one input at a time, with one decoded page resident at a time."""
from __future__ import annotations

import os
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pikepdf
import pypdfium2 as pdfium
from PIL import Image, ImageOps

from .engine import LIMIT, Cancelled, JobError, Result, export, fingerprint, prepare
from .images import HEIF_EXTENSIONS
from .office import OFFICE, export_office

FORMATS = {
    "JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "AVIF": ".avif",
    "TIFF": ".tiff", "BMP": ".bmp", "GIF": ".gif", "PDF": ".pdf", **OFFICE,
}


@dataclass(frozen=True)
class Converted:
    source: Path
    stamp: tuple
    original_size: int
    files: tuple[tuple[Result, Path], ...]

    @property
    def size(self):
        return sum(result.size for result, _ in self.files)

    @property
    def prepared(self):
        return self.files[0][0].prepared

    @property
    def method(self):
        return self.files[0][0].prepared.suffix[1:].upper()

    @property
    def meets_target(self):
        return all(result.size <= result.target for result, _ in self.files)

    def save(self, folder: Path):
        if fingerprint(self.source) != self.stamp:
            raise JobError("The source file changed. Add it again.")
        saved = []
        try:
            for result, relative in self.files:
                saved.append(export(result, folder, relative))
        except (JobError, OSError):
            for path in saved:
                path.unlink(missing_ok=True)
            raise
        return saved[0] if len(saved) == 1 else saved[0].parent


def render_pdf(path, check):
    with pdfium.PdfDocument(path) as document:
        for index in range(len(document)):
            check()
            with closing(document[index]) as page:
                width, height = page.get_size()
                scale = min(150 / 72, 3072 / max(width, height))
                with closing(page.render(scale=scale, draw_annots=True)) as bitmap:
                    yield bitmap.to_pil().copy()


def read_images(path, check):
    with Image.open(path) as document:
        for index in range(getattr(document, "n_frames", 1)):
            check()
            document.seek(index)
            if document.width * document.height > 30_000_000:
                raise JobError("The image exceeds the 30 megapixel conversion limit.")
            yield ImageOps.exif_transpose(document)


def read_heif(source, scratch, check):
    frames = scratch / "heif-frames"
    frames.mkdir()
    if sys.platform == "darwin":
        from .macos_heic import decode_heic

        with closing(decode_heic(source, frames)) as decoded:
            for path in decoded:
                yield from read_images(path, check)
                path.unlink()
        return
    if getattr(sys, "frozen", False):
        name = "myl-heic-decoder.exe" if os.name == "nt" else "myl-heic-decoder"
        command = [str(Path(sys._MEIPASS) / "codecs" / name)]
    else:
        command = [sys.executable, str(Path(__file__).resolve().parents[1] / "tools" / "heic_decoder.py")]
    environment = os.environ.copy()
    environment["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    check()
    run = subprocess.run(
        [*command, str(source), str(frames)], env=environment, capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    if run.returncode:
        raise JobError("HEIC görseli açılamadı.")
    for path in sorted(frames.glob("*.png")):
        yield from read_images(path, check)
        path.unlink()


def pixels(frame, format_name):
    if format_name in ("JPEG", "PDF", "BMP"):
        if frame.has_transparency_data:
            alpha = frame.convert("RGBA")
            background = Image.new("RGB", alpha.size, "white")
            background.paste(alpha, mask=alpha.getchannel("A"))
            return background
        return frame.convert("RGB")
    if frame.mode in ("CMYK", "I", "F", "I;16") and format_name in ("WEBP", "AVIF", "GIF"):
        return frame.convert("RGB")
    return frame


def save_frame(frame, output, format_name):
    options = {
        "JPEG": {"quality": 94, "subsampling": 0},
        "WEBP": {"quality": 91, "method": 3},
        "AVIF": {"quality": 88, "speed": 7},
        "PDF": {"resolution": 150, "quality": 90},
        "TIFF": {"compression": "tiff_adobe_deflate"},
    }.get(format_name, {})
    encoded = pixels(frame, format_name)
    profile = frame.info.get("icc_profile")
    if profile and encoded.mode == frame.mode and format_name in ("JPEG", "PNG", "WEBP", "AVIF", "TIFF"):
        options["icc_profile"] = profile
    encoded.save(output, format=format_name, **options)


def convert(source, relative, scratch, format_name, cancelled, *, reduction=None) -> Converted:
    def check():
        if cancelled():
            raise Cancelled()

    stamp = fingerprint(source)
    suffix = FORMATS[format_name]
    pdf_source = source.suffix.lower() == ".pdf"
    if pdf_source and format_name == "PDF":
        raise JobError("Choose an image format for a PDF source.")
    generated = []
    output_pdf = scratch / "converted.pdf"
    if pdf_source:
        frames = render_pdf(source, check)
    elif source.suffix.lower() in HEIF_EXTENSIONS:
        frames = read_heif(source, scratch, check)
    else:
        frames = read_images(source, check)
    with closing(frames):
        if format_name in OFFICE:
            path = scratch / ("converted" + suffix)
            export_office(source, frames, path, check)
            generated.append(path)
            reduction = None
        elif format_name == "PDF":
            with pikepdf.Pdf.new() as combined:
                for frame in frames:
                    check()
                    one_page = scratch / "page.pdf"
                    save_frame(frame, one_page, "PDF")
                    with pikepdf.Pdf.open(one_page) as page_pdf:
                        combined.pages.extend(page_pdf.pages)
                    one_page.unlink()
                if not combined.pages:
                    raise JobError("No pages were found.")
                combined.save(output_pdf)
            generated.append(output_pdf)
        else:
            for index, frame in enumerate(frames, 1):
                check()
                target = scratch / f"page-{index}{suffix}"
                save_frame(frame, target, format_name)
                generated.append(target)
    if not generated:
        raise JobError("No pages were found.")
    results = []
    multiple = len(generated) > 1
    stamp_suffix = "converted"
    check()
    for index, path in enumerate(generated, 1):
        check()
        if reduction is None:
            converted_stamp = fingerprint(path)
            size = converted_stamp[0]
            actual = Result(path, path, size, size, size, format_name, converted_stamp, size_limit=None)
        else:
            prepared = scratch / f"output-{index}"
            prepared.mkdir()
            size_limit = LIMIT if reduction == 0 else None
            actual = prepare(path, prepared, reduction, True, cancelled, size_limit=size_limit)
        page_suffix = f"_p{index:03}" if multiple else ""
        name = relative.with_name(f"{relative.stem}_{stamp_suffix}{page_suffix}{suffix}")
        results.append((actual, name))
    if fingerprint(source) != stamp:
        raise JobError("The source file changed. Add it again.")
    return Converted(source, stamp, stamp[0], tuple(results))
