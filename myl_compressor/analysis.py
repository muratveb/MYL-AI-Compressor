"""Read only a small prefix to validate each queued file."""
from pathlib import Path

from .engine import JobError, fingerprint
from .images import IMAGE_FORMATS

SIGNATURES = {
    "JPEG": (b"\xff\xd8\xff",),
    "PNG": (b"\x89PNG\r\n\x1a\n",),
    "GIF": (b"GIF87a", b"GIF89a"),
    "BMP": (b"BM",),
    "TIFF": (b"II*\0", b"MM\0*", b"II+\0", b"MM\0+"),
}


def inspect_file(source: Path) -> tuple[int, int, int, int]:
    stamp = fingerprint(source)
    with source.open("rb") as stream:
        data = stream.read(1024)
    kind = IMAGE_FORMATS.get(source.suffix.lower(), "PDF")
    if kind == "PDF":
        valid = b"%PDF-" in data
    elif kind == "WEBP":
        valid = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    elif kind == "AVIF":
        valid = data[4:8] == b"ftyp" and any(
            data[index:index + 4] in (b"avif", b"avis") for index in range(8, min(len(data), 64), 4)
        )
    else:
        valid = data.startswith(SIGNATURES[kind])
    if not valid:
        raise JobError("File header does not match the selected format.")
    return stamp
