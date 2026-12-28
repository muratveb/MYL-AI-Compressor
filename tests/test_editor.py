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

    def test_gain_and_reordered_export(self):
        from array import array
        from myl_compressor.edit_audio import amplify

        signal = array("h", [-32000, -1000, 0, 1000, 32000]).tobytes()
        self.assertEqual(amplify(signal, 0), signal)
        boosted = array("h", amplify(signal, 6))
        self.assertEqual(boosted[1:4].tolist(), [-1995, 0, 1995])
        self.assertTrue(-32768 < boosted[0] < -32000 and 32000 < boosted[4] < 32767)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "order.mp4"
            make_video(source)
            clips = [(source, Path(source.name), inspect_clip(source), [(700, 1000), (0, 700)])]
            levels = []
            for gain in (0, 6):
                result = edit_video(clips, root, lambda: False, gain=gain, bitrate=256)
                with av.open(str(result.prepared)) as movie:
                    samples = [v for frame in movie.decode(audio=0)
                               for v in memoryview(frame.planes[0]).cast("f")[:frame.samples]]
                    levels.append(sum(abs(v) for v in samples) / len(samples))
            self.assertGreater(levels[1], levels[0] * 1.6)
            with av.open(str(root / "order-only.mp4"), "w") as movie:
                video = movie.add_stream("mpeg4", rate=10)
                video.cctx.width = video.cctx.height = 64
                for i in range(10):
                    frame = av.VideoFrame(64, 64, "yuv420p")
                    for j, plane in enumerate(frame.planes):
                        plane.update(bytes([128 if j else 20 + i*20]) * plane.buffer_size)
                    movie.mux(video.encode(frame))
                movie.mux(video.encode(None))
            path = root / "order-only.mp4"
            clips = [(path, Path(path.name), inspect_clip(path), [(700, 1000), (0, 300), (300, 700)])]
            result = edit_video(clips, root, lambda: False)
            with av.open(str(result.prepared)) as movie:
                order = [round((bytes(f.planes[0])[0]-20)/20) for f in movie.decode(video=0)]
                self.assertEqual(order, [7, 8, 9, 0, 1, 2, 3, 4, 5, 6])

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
