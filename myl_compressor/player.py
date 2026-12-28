"""A local-only player for the selected input and its prepared audio track."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PySide6.QtWidgets import QHBoxLayout, QSlider

from .i18n import bind
from .widgets import ThemedCombo, button, glyph, label


def clock(ms):
    minutes, seconds = divmod(max(0, ms) // 1000, 60)
    return f"{minutes}:{seconds:02}"


def show_player(parent, source, prepared=None):
    dialog = parent.dialog("Önizlemeyi aç", 740)
    dialog.setMinimumWidth(620)
    tracks = ThemedCombo()
    tracks.addItem(source.name, str(source))
    if prepared:
        tracks.addItem(f"{source.stem} → {prepared.suffix[1:].upper()}", str(prepared))
        tracks.setCurrentIndex(1)
    dialog.content.addWidget(tracks)
    screen = label("")
    screen.setFixedSize(664, 338)
    screen.setAlignment(Qt.AlignmentFlag.AlignCenter)
    screen.setStyleSheet(f"background:{parent.colors['raised']}; border-radius:14px")
    dialog.content.addWidget(screen, 0, Qt.AlignmentFlag.AlignCenter)
    player = QMediaPlayer(dialog)
    sink = QVideoSink(dialog)
    output = QAudioOutput(dialog)
    player.setAudioOutput(output)
    player.setVideoSink(sink)
    seek = QSlider(Qt.Orientation.Horizontal)
    seek.setRange(0, 0)
    seek.setEnabled(False)
    dialog.content.addWidget(seek)
    controls = QHBoxLayout()
    dialog.content.addLayout(controls)
    state = QMediaPlayer.PlaybackState
    elapsed = label("0:00 / 0:00", "muted")

    def toggle():
        if player.playbackState() == state.PlayingState:
            player.pause()
        else:
            player.play()

    play = button("Oynat", toggle, "primary")
    controls.addWidget(play)
    controls.addWidget(elapsed)
    controls.addStretch()
    mute = button("", lambda: output.setMuted(not output.isMuted()), "ghost", "Ses")
    bind(mute, "Ses", "setAccessibleName")
    controls.addWidget(mute)
    volume = QSlider(Qt.Orientation.Horizontal)
    bind(volume, "Ses", "setAccessibleName")
    volume.setRange(0, 100)
    volume.setFixedWidth(115)
    volume.setValue(65)
    output.setVolume(.65)
    volume.valueChanged.connect(lambda value: output.setVolume(value / 100))
    controls.addWidget(volume)
    controls.addWidget(button("Kapat", dialog.accept))

    def sound_icon(muted):
        mute.setIcon(glyph("muted" if muted else "sound", parent.colors["strong"]))

    def position(ms):
        if not seek.isSliderDown():
            seek.setValue(ms)
        elapsed.setText(f"{clock(ms)} / {clock(player.duration())}")

    def draw(frame):
        if frame.isValid() and player.hasVideo():
            screen.setPixmap(QPixmap.fromImage(frame.toImage()).scaled(
                screen.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def load():
        player.stop()
        screen.setPixmap(glyph("wave", parent.colors["strong"]).pixmap(96, 96))
        player.setSource(QUrl.fromLocalFile(tracks.currentData()))
        player.play()

    sound_icon(False)
    output.mutedChanged.connect(sound_icon)
    sink.videoFrameChanged.connect(draw)
    player.positionChanged.connect(position)
    player.durationChanged.connect(lambda ms: seek.setMaximum(max(0, ms)))
    player.seekableChanged.connect(seek.setEnabled)
    seek.sliderReleased.connect(lambda: player.setPosition(seek.value()))
    seek.actionTriggered.connect(lambda _: player.setPosition(seek.sliderPosition()) if not seek.isSliderDown() else None)
    player.playbackStateChanged.connect(lambda current: bind(
        play, "Duraklat" if current == state.PlayingState else "Oynat"))
    player.errorOccurred.connect(lambda *_: bind(screen, "Önizleme açılamadı"))
    tracks.currentIndexChanged.connect(load)
    try:
        load()
        dialog.exec()
    finally:
        player.stop()
        player.setSource(QUrl())
        player.setVideoSink(None)
        dialog.deleteLater()
