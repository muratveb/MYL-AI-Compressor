from __future__ import annotations

import os
import shutil
import stat
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pikepdf
from PIL import Image

from .images import IMAGE_FORMATS, compress_image
from .pdfs import compress_pdf

LIMIT = 999_999
EXTENSIONS = frozenset({".pdf", *IMAGE_FORMATS})


class JobError(Exception):
    """A file could not be prepared or saved."""


class Cancelled(Exception):
    """A newer preview replaced this one."""


@dataclass(frozen=True)
class Result:
    source: Path
    prepared: Path
    original_size: int
    size: int
    target: int
    method: str
    stamp: tuple[int, int, int, int]
    size_limit: int | None = LIMIT


def fingerprint(path: Path) -> tuple[int, int, int, int]:
    st = path.stat()
    # Finder tags and permissions can change ctime without editing the file.
    # Device + inode identify replacement, mtime and length identify edits.
    return st.st_size, st.st_mtime_ns, st.st_dev, st.st_ino


def target_size(size: int, reduction: int, size_limit: int | None = LIMIT) -> int:
    if not 0 <= reduction <= 95:
        raise ValueError("Sıkıştırma hedefi %0 ile %95 arasında olmalı.")
    target = max(1, size * (100 - reduction) // 100)
    return min(size_limit, target) if size_limit is not None else target


def prepare(source: Path, scratch: Path, reduction: int, allow_raster: bool,
            cancelled: Callable[[], bool] = lambda: False, *, size_limit: int | None = LIMIT) -> Result:
    stamp = fingerprint(source)
    size = stamp[0]
    target = target_size(size, reduction, size_limit)
    suffix = source.suffix.lower()
    if suffix not in EXTENSIONS:
        raise JobError("Desteklenmeyen dosya türü.")
    prepared = scratch / f"ready{suffix}"
    candidate = scratch / "candidate"
    best_size = size if fits_limit(size, size_limit) else None
    best_method = "Özgün kopya"

    def check() -> None:
        if cancelled():
            raise Cancelled()

    def consider(method: str) -> bool:
        nonlocal best_size, best_method
        check()
        produced_size = candidate.stat().st_size
        if fits_limit(produced_size, size_limit) and (best_size is None or produced_size < best_size):
            candidate.replace(prepared)
            best_size, best_method = produced_size, method
        return best_size is not None and best_size <= target

    try:
        check()
        if suffix == ".pdf":
            reason = compress_pdf(source, candidate, size <= target, allow_raster, check, consider)
        else:
            reason = compress_image(source, candidate, size <= target, check, consider)
        check()
        if best_size is None:
            raise JobError(reason or "1 MB altına güvenli bir çıktı hazırlanamadı.")
        if best_method == "Özgün kopya":
            shutil.copyfile(source, prepared)
        if fingerprint(source) != stamp or prepared.stat().st_size != best_size:
            raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
        return Result(source, prepared, size, best_size, target, best_method, stamp, size_limit)
    except pikepdf.PasswordError as exc:
        raise JobError("PDF parola korumalı.") from exc
    except (pikepdf.PdfError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise JobError(f"Dosya işlenemedi. {exc}") from exc
    finally:
        candidate.unlink(missing_ok=True)


def fits_limit(size: int, size_limit: int | None) -> bool:
    return size > 0 and (size_limit is None or size <= size_limit)


def check_output(result: Result, size: int) -> None:
    if fingerprint(result.source) != result.stamp:
        raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
    if not fits_limit(size, result.size_limit):
        raise JobError("Hazırlanan çıktı 1 MB sınırı kontrolünü geçemedi.")
    if size != result.size:
        raise JobError("Hazırlanan çıktı değişti. Dosyayı yeniden işleyin.")


def checked_output(result: Result) -> bytes:
    data = result.prepared.read_bytes()
    check_output(result, len(data))
    return data


def overwrite(result: Result) -> bool:
    """Replace a verified source atomically; return False for original copies."""
    data = checked_output(result)
    if result.method == "Özgün kopya":
        return False
    source = result.source
    mode = stat.S_IMODE(source.stat().st_mode)
    if os.name == "nt" and not mode & stat.S_IWRITE:
        raise JobError("Dosya salt okunur.")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=source.parent, prefix=".myl-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if source.is_symlink() or fingerprint(source) != result.stamp:
            raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
        temp.chmod(mode)
        os.replace(temp, source)
        temp = None
        return True
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def export(result: Result, output: Path, relative: Path) -> Path:
    check_output(result, result.prepared.stat().st_size)
    root = output.resolve()
    parent = (root / relative.parent).resolve()
    if not parent.is_relative_to(root):
        raise JobError("Çıktı yolu seçilen klasörün dışında.")
    parent.mkdir(parents=True, exist_ok=True)
    for number in range(1, 10_001):
        extra = "" if number == 1 else f"_{number}"
        filename = f"{relative.stem}_myl{extra}{relative.suffix.lower()}"
        destination = parent / filename
        try:
            stream = destination.open("xb")
        except FileExistsError:
            continue
        try:
            with stream, result.prepared.open("rb") as prepared:
                shutil.copyfileobj(prepared, stream)
                check_output(result, stream.tell())
        except (OSError, JobError):
            destination.unlink(missing_ok=True)
            raise
        return destination
    raise JobError("Bu dosya için kullanılabilir çıktı adı bulunamadı.")
