import tempfile
import unittest
from pathlib import Path

import av

from myl_compressor.audio import convert_audio
from myl_compressor.engine import Cancelled, JobError
from myl_compressor.video import VIDEO_OUTPUTS, convert_video, inspect_video
from tests.test_audio import make_video


class VideoTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.clip = self.root / "Deneme 1.mov"
        make_video(self.clip)

    def convert(self, kind, cancel=False):
        return convert_video(self.clip, Path(self.clip.name), self.root, kind, lambda: cancel)

    def test_all_video_outputs(self):
        stamp = inspect_video(self.clip)
        for kind in VIDEO_OUTPUTS:
            with self.subTest(kind=kind):
                saved = self.convert(kind).save(self.root)
                self.assertEqual(saved.suffix, "." + kind.lower())
                with av.open(str(saved)) as file:
                    self.assertEqual(len(list(file.decode(video=0))), 10)
                with av.open(str(saved)) as file:
                    audio = list(file.decode(audio=0))
                    self.assertAlmostEqual(sum(f.samples / f.sample_rate for f in audio), 1, delta=.08)
                    self.assertTrue(any(bytes(audio[5].planes[0])))
        self.assertEqual(inspect_video(self.clip), stamp)

    def test_silent_portrait(self):
        make_video(self.clip, sound=False, portrait=True)
        with av.open(str(self.convert("MP4").prepared)) as file:
            self.assertFalse(file.streams.audio)
            frame = next(file.decode(video=0))
            self.assertEqual((frame.width, frame.height, frame.rotation), (64, 96, 0))

    def test_cancel_and_reject_audio_only(self):
        with self.assertRaises(Cancelled):
            self.convert("MKV", cancel=True)
        self.assertFalse((self.root / "video.mkv").exists())
        audio = convert_audio(self.clip, Path("a.mov"), self.root, "MP3", 192, lambda: False)
        with self.assertRaises(JobError):
            inspect_video(audio.prepared)
