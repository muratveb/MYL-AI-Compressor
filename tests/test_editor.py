import tempfile
import unittest
from pathlib import Path

import av

from myl_compressor.editor import cut, edit_video, inspect_clip
from myl_compressor.engine import Cancelled, JobError
from tests.test_audio import make_video


class EditorTests(unittest.TestCase):
    def test_intervals(self):
        ranges = cut([(0, 1000)], 100, 900, True)
        ranges = cut(ranges, 200, 300, False)
        self.assertEqual(cut(ranges, 500, 800, False), [(100, 200), (300, 500), (800, 900)])
        with self.assertRaises(ValueError):
            cut(ranges, 0, 1000, False)

    def test_join_with_silent_portrait(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            clips = []
            for i in range(3):
                path = root / f"clip{i}.mp4"
                make_video(path, sound=i != 1, portrait=i == 1)
                clips.append((path, Path(path.name), inspect_clip(path), [(100, 400), (600, 900)]))
            with self.assertRaises(Cancelled):
                edit_video(clips, root, lambda: True)
            result = edit_video(clips, root, lambda: False)
            with av.open(str(result.save(root))) as movie:
                self.assertAlmostEqual(movie.duration / av.time_base, 1.8, delta=.05)
                frames = list(movie.decode())
                video = [f for f in frames if isinstance(f, av.VideoFrame)]
                self.assertEqual(len(video), 18)
                self.assertEqual([round(f.time * 10) for f in video], list(range(18)))
                audio = [f for f in frames if isinstance(f, av.AudioFrame)]
                self.assertAlmostEqual(sum(f.samples for f in audio) / 48000, 1.8, delta=.04)
                self.assertTrue(any(any(bytes(f.planes[0])[:100]) for f in audio if f.time > 1.3))
            path.write_bytes(b"changed")
            with self.assertRaises(JobError):
                edit_video(clips, root, lambda: False)
