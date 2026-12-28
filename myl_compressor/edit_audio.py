"""Shared editor gain and peak protection for preview and AAC export."""
from array import array
from functools import lru_cache
from math import tanh

from PySide6.QtCore import QTimer, Qt
from PySide6.QtMultimedia import QAudioBufferOutput, QAudioFormat, QAudioSink, QMediaDevices
from PySide6.QtWidgets import QHBoxLayout, QSlider

from .i18n import bind
from .widgets import label


@lru_cache(maxsize=3)
def gain_table(db):
    multiplier = 10 ** (db / 20)
    # Keep quiet samples linear. Round loud peaks towards full scale instead
    # of overflowing signed PCM or cutting off the top of the waveform.
    def value(sample):
        level = sample * multiplier
        if abs(level) <= 26000:
            return round(level)
        excess = abs(level) - 26000
        peak = 26000 + 6600 * tanh(excess / 6600)
        return round(peak if level > 0 else -peak)

    return array("h", (value(i) for i in range(-32768, 32768)))


def amplify(pcm, db):
    if not db:
        return pcm
    table = gain_table(db)
    return array("h", (table[x + 32768] for x in memoryview(pcm).cast("h"))).tobytes()


def audio_slider(layout, title, values, suffix, initial):
    heading = QHBoxLayout()
    heading.addWidget(label(title, "muted"))
    heading.addStretch()
    number = label("", "annotation")
    heading.addWidget(number)
    layout.addLayout(heading)
    slider = QSlider(Qt.Orientation.Horizontal)
    bind(slider, title, "setAccessibleName")
    slider.setMinimumHeight(21)
    slider.setRange(0, len(values)-1)
    slider.setValue(initial)
    def display(index):
        prefix = "+" if suffix == "dB" and index else ""
        number.setText(f"{prefix}{values[index]} {suffix}")
    display(initial)
    slider.valueChanged.connect(display)
    layout.addWidget(slider)
    return slider


RATES = (128, 160, 192, 256, 320)
GAIN = tuple(range(13))


class Monitor:
    """Feed bounded, gain-adjusted PCM to the audio device as Qt decodes it."""
    def __init__(self, player, output, slider, dialog):
        self.player, self.output, self.slider = player, output, slider
        self.sink = self.device = None
        self.pending = bytearray()
        self.timer = QTimer(dialog, interval=10)
        self.timer.timeout.connect(self.drain)
        fmt = QAudioFormat()
        fmt.setChannelCount(2)
        fmt.setSampleRate(48000)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        device = QMediaDevices.defaultAudioOutput()
        if device.isNull() or not device.isFormatSupported(fmt):
            return
        self.sink = QAudioSink(device, fmt, dialog)
        self.sink.setBufferSize(16384)
        self.device = self.sink.start()
        if self.device is None:
            return
        player.setAudioOutput(None)
        self.buffers = QAudioBufferOutput(fmt, dialog)
        player.setAudioBufferOutput(self.buffers)
        self.buffers.audioBufferReceived.connect(self.receive)
        output.volumeChanged.connect(self.volume)
        output.mutedChanged.connect(self.volume)
        player.playingChanged.connect(self.playing)
        self.volume()

    def volume(self):
        self.sink.setVolume(0 if self.output.isMuted() else self.output.volume())

    def playing(self, active):
        if not active:
            self.flush()

    def flush(self):
        self.timer.stop()
        self.pending.clear()
        if self.device is not None:
            self.sink.reset()
            self.device = self.sink.start()
            self.volume()

    def receive(self, block):
        if self.device is None or not block.isValid() or not self.player.isPlaying():
            return
        self.pending.extend(amplify(bytes(block.constData()), self.slider.value()))
        if len(self.pending) > 48000:
            del self.pending[:-48000]
        self.drain()

    def drain(self):
        if not self.pending:
            self.timer.stop()
            return
        count = min(len(self.pending), self.sink.bytesFree()) // 4 * 4
        if count:
            sent = self.device.write(bytes(self.pending[:count]))
            if sent > 0:
                del self.pending[:sent]
        if self.pending:
            self.timer.start()

    def close(self):
        self.timer.stop()
        if self.sink is not None:
            self.device = None
            self.sink.stop()
            # Destroy the buffer tap while its player is still alive. Qt's
            # destructor detaches itself from that player.
            if hasattr(self, "buffers"):
                from shiboken6 import delete
                delete(self.buffers)
