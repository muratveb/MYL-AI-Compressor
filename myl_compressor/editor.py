"""Bounded-memory, local MP4 editing. Intervals are half-open milliseconds."""
from fractions import Fraction

from .audio import media_source
from .conversion import Converted
from .engine import Cancelled, JobError, Result, fingerprint
from .video import rotation_filter, video_track


def cut(ranges, start, end, keep):
    if start >= end:
        raise ValueError()
    pieces = []
    for a, b in ranges:
        candidates = [(max(a, start), min(b, end))] if keep else [(a, min(start, b)), (max(a, end), b)]
        pieces.extend((left, right) for left, right in candidates if left < right)
    if not pieces:
        raise ValueError()
    return pieces


def duration_ms(container):
    track = video_track(container)
    if track.duration and track.time_base:
        return round(track.duration * track.time_base * 1000)
    return round((container.duration or 0) / 1000)


def inspect_clip(source):
    with media_source(source) as container:
        if duration_ms(container) <= 0:
            raise JobError("Medya dosyası okunamadı.")
    return fingerprint(source)


def fit_frame(frame, width, height):
    if (frame.width, frame.height) == (width, height):
        return frame
    import av
    from PIL import Image
    scale = min(width / frame.width, height / frame.height)
    w, h = max(1, round(frame.width * scale)), max(1, round(frame.height * scale))
    scaled = frame.reformat(width=w, height=h, format="rgb24")
    if (w, h) == (width, height):
        return scaled
    canvas = Image.new("RGB", (width, height))
    canvas.paste(scaled.to_image(), ((width - w) // 2, (height - h) // 2))
    return av.VideoFrame.from_image(canvas)


def edit_video(clips, scratch, cancelled, *, gain=0, bitrate=128):
    from .edit_audio import amplify
    import av

    def check():
        if cancelled():
            raise Cancelled()

    def verify():
        for source, _, stamp, _ in clips:
            check()
            if fingerprint(source) != stamp:
                raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")

    verify()
    output = scratch / "edit.mp4"
    plans = []
    has_audio = False
    for source, _, _, ranges in clips:
        with media_source(source) as probe:
            video = video_track(probe)
            duration = duration_ms(probe)
            frame = next(probe.decode(video), None)
            if frame is None or duration <= 0:
                raise JobError("Bu dosyada video bulunamadı.")
            angle = frame.rotation % 360
            if not plans:
                width, height = frame.width, frame.height
                if angle in (90, 270):
                    width, height = height, width
                scale = min(1, 1920 / max(width, height))
                width, height = (max(2, int(v * scale) // 2 * 2) for v in (width, height))
                rate = video.average_rate or Fraction(30)
            has_audio |= bool(probe.streams.audio)
            # An intact split is just an edit marker. Avoid extra seeks and
            # resampler resets when neither side has been removed.
            spans = []
            for left, right in ranges or [(0, duration)]:
                if spans and spans[-1][1] == left:
                    spans[-1] = (spans[-1][0], right)
                else:
                    spans.append((left, right))
            plans.append((source, angle, spans))
            del frame

    try:
        with av.open(str(output), "w") as dest:
            picture = dest.add_stream("libx264", rate=rate)
            ctx = picture.cctx
            ctx.width, ctx.height = width, height
            ctx.pix_fmt = "yuv420p"
            ctx.thread_count = 2
            ctx.time_base = Fraction(1, 90000)
            ctx.options = {"preset": "veryfast", "crf": "21", "tune": "zerolatency"}
            if has_audio:
                sound = dest.add_stream("aac", rate=48000)
                sound.cctx.layout = "stereo"
                sound.cctx.bit_rate = bitrate * 1000
            written = elapsed = 0
            last_pts = -1

            def send(samples, data=None):
                nonlocal written
                while samples > 0:
                    check()
                    count = min(samples, 4096)
                    block = av.AudioFrame(format="s16", layout="stereo", samples=count)
                    block.sample_rate = 48000
                    block.pts, block.time_base = written, Fraction(1, 48000)
                    block.planes[0].update(amplify(data[:count * 4], gain) if data is not None else bytes(count * 4))
                    dest.mux(sound.encode(block))
                    written += count
                    samples -= count
                    if data is not None:
                        data = data[count * 4:]

            for source, angle, ranges in plans:
                for start, end in ranges:
                    check()
                    with media_source(source) as container:
                        video = video_track(container)
                        video.codec_context.thread_count = 2
                        audio = next(iter(container.streams.audio), None)
                        origin = Fraction(container.start_time or 0, av.time_base)
                        if start:
                            container.seek(int((origin + Fraction(start, 1000)) * av.time_base), backward=True)
                        rotation = None
                        resampler = av.AudioResampler(format="s16", layout="stereo", rate=48000)
                        stop = (elapsed + end - start) * 48
                        previous = last_pts

                        def write_audio(block):
                            when = round((block.pts * block.time_base - origin) * 48000) + (elapsed - start) * 48
                            left = max(written, when)
                            right = min(stop, when + block.samples)
                            if right > left:
                                send(left - written)
                                send(right - left, bytes(block.planes[0])[(left - when) * 4:])

                        for frame in container.decode(*([video, audio] if audio else [video])):
                            check()
                            if frame.pts is None:
                                continue
                            ms = (frame.pts * frame.time_base - origin) * 1000
                            if ms > end + 250:
                                break
                            if isinstance(frame, av.AudioFrame):
                                for block in resampler.resample(frame):
                                    write_audio(block)
                            elif start <= ms < end:
                                if angle in (90, 180, 270):
                                    if rotation is None:
                                        rotation = rotation_filter(frame, angle)
                                    rotation.push(frame)
                                    frame = rotation.pull()
                                frame = fit_frame(frame, width, height)
                                last_pts = max(last_pts + 1, round((elapsed + ms - start) * 90))
                                frame.pts, frame.time_base = last_pts, Fraction(1, 90000)
                                dest.mux(picture.encode(frame))
                                if has_audio and audio is None:
                                    send(round((elapsed + ms - start) * 48) - written)
                        if previous == last_pts:
                            raise JobError("Bu dosyada video bulunamadı.")
                        if audio:
                            for block in resampler.resample(None):
                                write_audio(block)
                        if has_audio:
                            send(stop - written)
                        elapsed += end - start
            dest.mux(picture.encode(None))
            if has_audio:
                dest.mux(sound.encode(None))
        verify()
        source, relative, stamp, _ = clips[0]
        saved = fingerprint(output)
        size = saved[0]
        result = Result(output, output, size, size, size, "MP4", saved, size_limit=None)
        name = relative.with_name(relative.stem + "_edit.mp4")
        return Converted(source, stamp, sum(c[2][0] for c in clips), ((result, name),))
    except Exception:
        output.unlink(missing_ok=True)
        raise
