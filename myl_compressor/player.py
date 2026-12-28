"""A local-only player for the selected input and its prepared audio track."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PySide6.QtWidgets import QHBoxLayout, QSlider, QLabel, QSizePolicy, QComboBox

from .i18n import bind
from .widgets import ThemedCombo, button, glyph, label


def clock(ms):
    minutes, seconds = divmod(max(0, ms) // 1000, 60)
    return f"{minutes}:{seconds:02}"


class Preview(QLabel):
    original = None

    def display(self, pixmap):
        self.original = pixmap
        self.setPixmap(pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.original is not None and not self.text():
            self.display(self.original)


def show_player(parent, source, prepared=None, *, editing=False, ranges=None, gain_control=None):
    dialog = parent.dialog("Klip düzenle" if editing else "Önizlemeyi aç", 740)
    dialog.setMinimumWidth(620)
    tracks = ThemedCombo()
    tracks.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    tracks.setMinimumContentsLength(12)
    tracks.addItem(source.name, str(source))
    if prepared:
        tracks.addItem(f"{source.stem} → {prepared.suffix[1:].upper()}", str(prepared))
        tracks.setCurrentIndex(1)
    dialog.content.addWidget(tracks)
    screen = Preview()
    screen.setObjectName("clipPreview")
    screen.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
    screen.setMinimumHeight(96 if editing else 160)
    dialog.resize(780, min(732 if editing else 540, parent.screen().availableGeometry().height()-30))
    dialog.setSizeGripEnabled(True)
    dialog.content.setSpacing(8)
    screen.setAlignment(Qt.AlignmentFlag.AlignCenter)
    screen.setStyleSheet(f"background:{parent.colors['raised']}; border-radius:14px")
    dialog.content.addWidget(screen, 1)
    player = QMediaPlayer(dialog)
    sink = QVideoSink(dialog)
    output = QAudioOutput(dialog)
    player.setAudioOutput(output)
    player.setVideoSink(sink)
    seek = QSlider(Qt.Orientation.Horizontal)
    seek.setRange(0, 0)
    seek.setEnabled(False)
    dialog.content.addWidget(seek)
    seek.setVisible(not editing)
    controls = QHBoxLayout()
    dialog.content.addLayout(controls)
    state = QMediaPlayer.PlaybackState
    elapsed = label("0:00 / 0:00", "muted")

    def toggle():
        if player.playbackState() == state.PlayingState:
            player.pause()
        elif editing:
            timeline.play()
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
    if editing:
        from .timeline import Timeline
        from .edit_audio import Monitor, GAIN, audio_slider

        controls.addWidget(button("Vazgeç", dialog.reject))
        gain = audio_slider(dialog.content, "Ses yükseltme", GAIN, "dB", gain_control.value() if gain_control else 0)
        gain.setObjectName("previewGain")
        monitor = Monitor(player, output, gain, dialog)
        timeline = Timeline(dialog, parent.colors, player, elapsed, ranges)
        timeline.flush_audio = monitor.flush
    else:
        controls.addWidget(button("Kapat", dialog.accept))

    def sound_icon(muted):
        mute.setIcon(glyph("muted" if muted else "sound", parent.colors["strong"]))

    def position(ms):
        if not seek.isSliderDown():
            seek.setValue(ms)
        elapsed.setText(f"{clock(ms)} / {clock(player.duration())}")

    def draw(frame):
        if editing and not timeline.visible_frame(frame.startTime() // 1000):
            return
        if frame.isValid() and player.hasVideo():
            screen.display(QPixmap.fromImage(frame.toImage()))

    def load():
        player.stop()
        screen.original = None
        screen.setPixmap(glyph("wave", parent.colors["strong"]).pixmap(96, 96))
        player.setSource(QUrl.fromLocalFile(tracks.currentData()))
        player.play()

    sound_icon(False)
    output.mutedChanged.connect(sound_icon)
    sink.videoFrameChanged.connect(draw)
    if not editing:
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
        if dialog.exec() and editing:
            if gain_control is not None:
                gain_control.setValue(gain.value())
            return timeline.parts
    finally:
        player.stop()
        if editing:
            monitor.close()
        player.setSource(QUrl())
        player.setVideoSink(None)
        dialog.deleteLater()
