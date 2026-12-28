"""Exercise real decoding and transport controls, without playing sound aloud."""
import tempfile
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtMultimedia import QMediaPlayer, QVideoSink, QAudioBufferOutput
from PySide6.QtWidgets import QApplication, QComboBox, QPushButton

from myl_compressor.app import App
from myl_compressor.audio import convert_audio
from myl_compressor.player import show_player
from .test_audio import make_video


def main():
    app = QApplication([])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        settings = QSettings(str(folder / "prefs.ini"), QSettings.Format.IniFormat)
        settings.setValue("appearance/language", "tr")
        window = App(settings)
        clip = folder / "Test.mp4"
        make_video(clip)
        result = convert_audio(clip, Path(clip.name), folder, "MP3", 192, lambda: False)
        seen = set()

        def inspect():
            dialog = app.activeModalWidget()
            player = dialog.findChild(QMediaPlayer)
            player.audioOutput().setMuted(True)
            buffers = QAudioBufferOutput(dialog)
            player.setAudioBufferOutput(buffers)
            picker = dialog.findChild(QComboBox)
            sink = dialog.findChild(QVideoSink)

            def audio(buffer):
                if buffer.isValid() and picker.currentIndex() == 1 and "mp3" not in seen:
                    seen.add("mp3")
                    QTimer.singleShot(0, switch)

            def switch():
                player.pause()
                if any(btn.text() == "Oynat" for btn in dialog.findChildren(QPushButton)):
                    seen.add("pause")
                picker.setCurrentIndex(0)

            def video(frame):
                if frame.isValid() and not frame.toImage().isNull():
                    seen.add("video")
                    dialog.accept()

            buffers.audioBufferReceived.connect(audio)
            sink.videoFrameChanged.connect(video)
            QTimer.singleShot(7000, dialog.reject)

        QTimer.singleShot(0, inspect)
        show_player(window, clip, result.prepared)
        assert seen == {"mp3", "pause", "video"}, seen
        print("MP3 decode, pause and MP4 frame passed")
        window.pool.shutdown()
        window.temp.cleanup()


if __name__ == "__main__":
    main()
