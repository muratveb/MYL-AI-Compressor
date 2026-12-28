"""Exercise the live timeline with a local synthetic MP4 and real Qt events."""
import tempfile
import traceback
from unittest.mock import patch
from pathlib import Path

import av
from PySide6.QtCore import QPoint, QSettings, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QSlider, QLabel

from myl_compressor.app import App
from myl_compressor.edit_audio import Monitor
from myl_compressor.editor import edit_video, inspect_clip
from myl_compressor.player import show_player
from myl_compressor.timeline import Timeline, edit_range
from tests.test_audio import make_video


def main():
    app = QApplication([])
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        window = App(QSettings(str(root / "test.ini"), QSettings.Format.IniFormat))
        source = root / "film.mp4"
        make_video(source)
        visited = []
        errors = []

        def exercise():
            dialog = app.activeModalWidget()
            try:
                t = dialog.findChild(Timeline)
                if not t.total:
                    QTimer.singleShot(50, exercise)
                    return
                if t.player.audioOutput():
                    t.player.audioOutput().setMuted(True)
                dialog.findChild(QSlider, "previewGain").setValue(6)

                def click(fraction):
                    x = 6 + round((t.width() - 12) * fraction)
                    QTest.mouseClick(t, Qt.MouseButton.LeftButton, pos=QPoint(x, 40))

                preview = dialog.findChild(QLabel, "clipPreview")
                t.player.pause()
                dialog.resize(760, 650)
                app.processEvents()
                small = preview.size(), t.width()
                dialog.resize(1260, 900)
                app.processEvents()
                assert preview.width() > small[0].width() and preview.height() > small[0].height()
                assert t.width() > small[1]
                dialog.resize(760, 650)
                app.processEvents()
                assert preview.size() == small[0] and t.width() == small[1]
                t.seek(500)
                t.zoom.setValue(100)
                app.processEvents()
                assert t.span <= t.width()-12 and t.pan.maximum() == t.total-t.span
                click(.5)
                before = t.cursor
                QTest.mouseClick(t, Qt.MouseButton.LeftButton,
                                 pos=QPoint(7+round((t.width()-12)*.5), 40))
                assert t.cursor == before+1
                t.zoom.setValue(0)
                assert t.span == t.total and t.pan.value() == 0
                click(.3)
                t.blade.click()
                click(.7)
                t.blade.click()
                assert len(t.parts) == 3, t.parts
                original = t.parts[:]

                def drag(start, finish):
                    a = QPoint(round(6 + (t.width()-12)*start), 40)
                    b = QPoint(round(6 + (t.width()-12)*finish), 40)
                    QTest.mouseDClick(t, Qt.MouseButton.LeftButton, pos=a)
                    QTest.mouseRelease(t, Qt.MouseButton.LeftButton, pos=a)
                    QTest.mousePress(t, Qt.MouseButton.LeftButton, pos=a)
                    QTest.mouseMove(t, b)
                    QTest.mouseRelease(t, Qt.MouseButton.LeftButton, pos=b)

                drag(.85, .01)
                assert t.parts == original[-1:] + original[:2], t.parts
                drag(.1, .99)
                assert t.parts == original
                t.undo()
                assert t.parts[0] == original[2]
                t.undo()
                click(.5)
                assert t.selected == 1
                QTest.keyClick(t, Qt.Key.Key_Delete)
                assert len(t.parts) == 2, t.parts
                t.undo_button.click()
                assert len(t.parts) == 3
                t.trash.click()
                assert abs(t.total - t.duration * .6) <= 2, t.total
                assert t.spans[1][0] == t.spans[0][1]
                t.seek(0)
                t.player.positionChanged.connect(visited.append)
                t.play()
                QTimer.singleShot(1050, dialog.accept)
            except Exception:
                errors.append(traceback.format_exc())
                dialog.reject()

        QTimer.singleShot(200, exercise)
        timeout = QTimer(window, singleShot=True, interval=8000)
        timeout.timeout.connect(lambda: app.activeModalWidget().reject())
        timeout.start()
        heard = []
        real_receive = Monitor.receive

        def capture(monitor, block):
            if block.isValid():
                heard.append(block.frameCount())
            real_receive(monitor, block)

        def mute(monitor):
            monitor.sink.setVolume(0)

        with patch.object(Monitor, "volume", mute), patch.object(Monitor, "receive", capture):
            result = show_player(window, source, editing=True, gain_control=window.edit_gain)
        order = []
        def replay():
            t = app.activeModalWidget().findChild(Timeline)
            if not t.total:
                QTimer.singleShot(50, replay)
                return
            t.seek(0)
            t.player.positionChanged.connect(order.append)
            t.play()
            QTimer.singleShot(1500, app.activeModalWidget().accept)

        with patch.object(Monitor, "volume", mute):
            QTimer.singleShot(150, replay)
            show_player(window, source, editing=True, ranges=[(700, 1023), (0, 700)])
        print("Reordered preview", order)
        assert any(ms > 800 for ms in order) and any(200 < ms < 650 for ms in order), order
        print("Preview audio frames:", sum(heard))
        timeout.stop()
        assert not errors, errors
        assert window.edit_gain.value() == 6
        assert result and len(result) == 2, result
        assert any(0 < ms < 300 for ms in visited), visited
        assert any(ms >= 700 for ms in visited) and not any(400 < ms < 600 for ms in visited), visited
        assert edit_range(result, 100, 500, True)[0][0] == 100
        edited = edit_video([(source, Path(source.name), inspect_clip(source), result)], root, lambda: False)
        with av.open(str(edited.prepared)) as movie:
            assert abs(movie.duration - 600000) < 110000, movie.duration
        print("Split, keyboard delete, undo, ripple delete, playback skip and MP4 passed", result, visited)


if __name__ == "__main__":
    main()
