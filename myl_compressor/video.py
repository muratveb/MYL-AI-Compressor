"""Offline video transcoding. Keep the first real video and optional audio track."""
from fractions import Fraction

from .audio import media_source
from .conversion import Converted
from .engine import Cancelled, JobError, Result, fingerprint

VIDEO_OUTPUTS = {
    "MP4": ("libx264", "aac"),
    "MOV": ("libx264", "aac"),
    "MKV": ("libx264", "aac"),
    "WebM": ("libvpx-vp9", "libopus"),
}


def video_track(container):
    import av

    for stream in container.streams.video:
        if not stream.disposition & av.stream.Disposition.attached_pic:
            return stream
    raise JobError("Bu dosyada video bulunamadı.")


def inspect_video(source):
    stamp = fingerprint(source)
    try:
        with media_source(source) as container:
            video_track(container)
    except (ValueError, OSError, KeyError) as error:
        raise JobError("Medya dosyası okunamadı.") from error
    return stamp


def rotation_filter(frame, angle):
    import av

    graph = av.filter.Graph()
    last = graph.add_buffer(template=frame)
    for direction in {90: ("cclock",), 180: ("clock", "clock"), 270: ("clock",)}[angle]:
        transform = graph.add("transpose", direction)
        last.link_to(transform)
        last = transform
    last.link_to(graph.add("buffersink"))
    graph.configure()
    return graph


def transcode(container, dest, kind, cancelled, angle, budget):
    import av

    video = video_track(container)
    audio = next(iter(container.streams.audio), None)
    codec, sound_codec = (VIDEO_OUTPUTS | {"AVI": ("libx264", "libmp3lame"),
                                           "M4V": ("libx264", "aac"), "3GP": ("libx264", "aac")})[kind]
    rate = video.average_rate or video.guessed_rate or Fraction(30)
    out = dest.add_stream(codec, rate=rate)
    ctx = out.cctx
    width, height = video.codec_context.width, video.codec_context.height
    if angle in (90, 270):
        width, height = height, width
    sound_rate = 160000
    if budget is not None:
        sound_rate = max(24000, min(128000, budget // 5))
        video_rate = max(48000, budget - (sound_rate if audio else 0))
        scale = min(1, (video_rate / (width * height * float(rate) * .08)) ** .5)
        width, height = max(2, round(width * scale)), max(2, round(height * scale))
    ctx.width = (width + 1) // 2 * 2
    ctx.height = (height + 1) // 2 * 2
    rotation = None
    ctx.pix_fmt = "yuv420p"
    ctx.time_base = Fraction(1, 90000)
    if video.sample_aspect_ratio:
        ctx.sample_aspect_ratio = 1 / video.sample_aspect_ratio if angle in (90, 270) else video.sample_aspect_ratio
    if codec == "libx264":
        ctx.options = {"preset": "veryfast", "crf": "21"}
    else:
        ctx.bit_rate = 0
        ctx.options = {"crf": "31", "deadline": "realtime", "cpu-used": "5"}
    if budget is not None:
        ctx.bit_rate = video_rate
        ctx.options = {k: v for k, v in ctx.options.items() if k != "crf"}
    streams = [video]
    if audio is not None:
        streams.append(audio)
        sound = dest.add_stream(sound_codec, rate=48000)
        sound.cctx.layout = "mono" if audio.codec_context.channels == 1 else "stereo"
        sound.cctx.bit_rate = sound_rate

    # Use the same time origin for both streams, including clips with delayed audio.
    start = Fraction(container.start_time or 0, av.time_base)
    frames = samples = 0
    for frame in container.decode(*streams):
        if cancelled():
            raise Cancelled()
        is_video = isinstance(frame, av.VideoFrame)
        if frame.pts is not None:
            frame.pts -= round(start / frame.time_base)
        if is_video:
            if frame.pts is None:
                frame.time_base = 1 / rate
                frame.pts = frames
            if angle in (90, 180, 270):
                if rotation is None:
                    rotation = rotation_filter(frame, angle)
                rotation.push(frame)
                frame = rotation.pull()
            frames += 1
            dest.mux(out.encode(frame))
        else:
            samples += frame.samples
            dest.mux(sound.encode(frame))
    if not frames:
        raise JobError("Bu dosyada video bulunamadı.")
    dest.mux(out.encode(None))
    if audio is not None:
        if not samples:
            raise JobError("Bu dosyada ses kanalı bulunamadı.")
        dest.mux(sound.encode(None))


def convert_video(source, relative, scratch, kind, cancelled, *, budget=None):
    import av

    stamp = fingerprint(source)
    output = scratch / ("video." + kind.lower())
    try:
        # Phone recordings often store portrait orientation in a display matrix.
        # Determine output dimensions before the first audio packet starts the muxer.
        with media_source(source) as probe:
            first = next(probe.decode(video_track(probe)), None)
            if first is None:
                raise JobError("Bu dosyada video bulunamadı.")
            angle = first.rotation % 360
            del first
        with media_source(source) as container, av.open(str(output), "w", format="mp4" if kind == "M4V" else None) as dest:
            transcode(container, dest, kind, cancelled, angle, budget)
        if cancelled():
            raise Cancelled()
        if fingerprint(source) != stamp:
            raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
        check = fingerprint(output)
        size = check[0]
        result = Result(output, output, size, size, size, kind, check, size_limit=None)
        return Converted(source, stamp, stamp[0], ((result, relative.with_suffix(output.suffix)),))
    except Exception:
        output.unlink(missing_ok=True)
        raise
