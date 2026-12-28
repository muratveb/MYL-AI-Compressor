"""Size-oriented media encoding. Never overwrite the source or change its extension."""
from .analysis import inspect_file
from .audio import DEMUXERS, convert_audio, inspect_audio, media_source
from .engine import Cancelled, JobError, Result, fingerprint, target_size
from .video import convert_video, inspect_video

VIDEO = {".mov", ".m4v", ".mp4", ".3gp", ".avi", ".mkv", ".webm"}


def inspect_compression(path):
    suffix = path.suffix.lower()
    if suffix not in DEMUXERS:
        return inspect_file(path)
    return (inspect_video if suffix in VIDEO else inspect_audio)(path)


def media_target(size, reduction):
    return target_size(size, reduction or 30, None)


def compress_media(source, relative, scratch, reduction, cancelled):
    if cancelled():
        raise Cancelled()
    stamp = fingerprint(source)
    target = media_target(stamp[0], reduction)
    suffix = source.suffix.lower()
    kind = "WebM" if suffix == ".webm" else suffix[1:].upper()
    with media_source(source) as container:
        duration = (container.duration or 0) / 1_000_000
        if duration <= 0:
            raise JobError("Medya dosyası okunamadı.")
        budget = int(target * 8 * .9 / duration)
    if suffix in VIDEO:
        converted = convert_video(source, relative, scratch, kind, cancelled, budget=budget)
    else:
        kbps = max(16, min(192, budget // 1000))
        converted = convert_audio(source, relative, scratch, kind, kbps, cancelled,
                                  ratio=target / stamp[0])
    if cancelled():
        raise Cancelled()
    if stamp != fingerprint(source):
        raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
    if not 0 < converted.size < stamp[0]:
        raise JobError("Dosya daha fazla küçültülemedi.")
    return Result(source, converted.prepared, stamp[0], converted.size, target, kind, stamp,
                  size_limit=None)
