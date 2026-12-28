import math
import tempfile
import unittest
from array import array
from pathlib import Path

import av

from myl_compressor.audio import OUTPUTS, convert_audio, inspect_audio
from myl_compressor.engine import Cancelled, JobError


def make_video(path, sound=True, portrait=False):
    with av.open(str(path), "w") as movie:
        video = movie.add_stream("mpeg4", rate=10)
        video.cctx.width = video.cctx.height = 64
        if portrait:
            video.cctx.width = 96
            video.set_display_rotation(90)
        audio = movie.add_stream("aac", rate=44100) if sound else None
        if audio:
            audio.cctx.layout = "mono"
        for i in range(10):
            frame = av.VideoFrame(video.cctx.width, 64, "yuv420p")
            for plane in frame.planes:
                plane.update(bytes([128]) * plane.buffer_size)
            movie.mux(video.encode(frame))
            if audio:
                tone = av.AudioFrame(format="s16", layout="mono", samples=4410)
                tone.sample_rate = 44100
                tone.planes[0].update(array("h", (int(15000 * math.sin(j * math.tau * 440 / 44100))
                                                  for j in range(4410))).tobytes())
                movie.mux(audio.encode(tone))
        movie.mux(video.encode(None))
        if audio:
            movie.mux(audio.encode(None))


class AudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "Örnek.MP4"
        make_video(self.source)

    def test_video_to_audio(self):
        before = inspect_audio(self.source)
        for kind in OUTPUTS:
            with self.subTest(kind=kind):
                job = convert_audio(self.source, Path("Klipler/Örnek.MP4"), self.root, kind, 192, lambda: False)
                saved = job.save(self.root)
                self.assertEqual(saved.suffix, "." + kind.lower())
                self.assertNotEqual(job.save(self.root), saved)
                inspect_audio(saved)
                with av.open(str(saved)) as media:
                    self.assertFalse(media.streams.video)
                    frames = list(media.decode(audio=0))
                    self.assertAlmostEqual(sum(f.samples / f.sample_rate for f in frames), 1, delta=.08)
                    self.assertTrue(any(bytes(frames[5].planes[0])))
        self.assertEqual(inspect_audio(self.source), before)

    def test_other_containers_and_audio_input(self):
        for extension in ("mov", "mkv"):
            with self.subTest(extension=extension):
                clip = self.root / ("clip." + extension)
                make_video(clip)
                wav = convert_audio(clip, Path(clip.name), self.root, "WAV", 192, lambda: False)
                audio = wav.save(self.root)
                job = convert_audio(audio, Path(audio.name), self.root, "MP3", 128, lambda: False)
                with av.open(str(job.save(self.root))) as media:
                    self.assertEqual(media.streams.audio[0].codec_context.bit_rate, 128000)
                    self.assertGreater(sum(f.samples for f in media.decode(audio=0)), 42000)

    def test_invalid_silent_cancel(self):
        with self.assertRaises(Cancelled):
            convert_audio(self.source, Path("x.mp4"), self.root, "MP3", 192, lambda: True)
        self.assertFalse((self.root / "audio.mp3").exists())
        make_video(self.source, False)
        with self.assertRaisesRegex(JobError, "ses kanalı"):
            inspect_audio(self.source)
        self.source.write_bytes(b"#EXTM3U\nhttps://example.invalid/not-a-media-file")
        with self.assertRaises(JobError):
            inspect_audio(self.source)
