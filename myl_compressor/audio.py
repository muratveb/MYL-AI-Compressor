"""Local media files only. Stream the first audio track without decoding video."""
from contextlib import contextmanager
from pathlib import Path

from .conversion import Converted
from .engine import Cancelled, JobError, Result, fingerprint

DEMUXERS = {
    **dict.fromkeys((".mp4", ".mov", ".m4v", ".3gp", ".m4a"), "mov"),
    ".mkv": "matroska", ".webm": "matroska", ".avi": "avi",
    ".mp3": "mp3", ".wav": "wav", ".flac": "flac", ".aac": "aac",
    ".ogg": "ogg", ".opus": "ogg",
}
OUTPUTS = {"MP3": "libmp3lame", "M4A": "aac", "WAV": "pcm_s16le", "FLAC": "flac"}


@contextmanager
def media_source(source: Path):
    import av

    # Force known containers, refuse playlists, external references and network I/O.
    with source.open("rb") as file, av.open(
        file, format=DEMUXERS[source.suffix.lower()], options={"protocol_whitelist": "pipe"}
    ) as container:
        yield container


@contextmanager
def audio_source(source: Path):
    with media_source(source) as container:
        if not container.streams.audio:
            raise JobError("Bu dosyada ses kanalı bulunamadı.")
        yield container, container.streams.audio[0]


def inspect_audio(source):
    stamp = fingerprint(source)
    try:
        with audio_source(source):
            return stamp
    except (ValueError, OSError, KeyError) as error:
        raise JobError("Medya dosyası okunamadı.") from error


def convert_audio(source, relative, scratch, kind, kbps, cancelled, *, ratio=None):
    import av

    stamp = fingerprint(source)
    output = scratch / ("audio." + kind.lower())
    try:
        with audio_source(source) as (container, track):
            rate = track.codec_context.sample_rate
            if not rate:
                raise JobError("Medya dosyası okunamadı.")
            if kind in ("MP3", "M4A") and rate not in (32000, 44100, 48000):
                rate = 48000
            codecs = OUTPUTS | {"OGG": "libopus", "OPUS": "libopus", "AAC": "aac"}
            if kind in ("OGG", "OPUS"):
                rate = 48000
            if ratio is not None and kind in ("WAV", "FLAC"):
                rate = min(rate, max(8000, int(rate * ratio * .96)))
            with av.open(str(output), "w") as dest:
                stream = dest.add_stream(codecs[kind], rate=rate)
                stream.cctx.layout = "mono" if track.codec_context.channels == 1 else "stereo"
                if kind not in ("WAV", "FLAC"):
                    stream.cctx.bit_rate = kbps * 1000
                samples = 0
                for frame in container.decode(track):
                    if cancelled():
                        raise Cancelled()
                    # Build a contiguous audio-only timeline independent of video timestamps.
                    frame.pts = None
                    samples += frame.samples
                    dest.mux(stream.encode(frame))
                if not samples:
                    raise JobError("Bu dosyada ses kanalı bulunamadı.")
                dest.mux(stream.encode(None))
        if fingerprint(source) != stamp:
            raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
        result_stamp = fingerprint(output)
        size = result_stamp[0]
        result = Result(output, output, size, size, size, kind, result_stamp, size_limit=None)
        return Converted(source, stamp, stamp[0], ((result, relative.with_suffix(output.suffix)),))
    except Exception:
        output.unlink(missing_ok=True)
        raise
