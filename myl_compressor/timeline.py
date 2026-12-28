"""A gapless edit timeline. Only the original file is opened for preview."""
from PySide6.QtCore import Qt, QRectF, QSize, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QShortcut, QKeySequence
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QDoubleSpinBox, QHBoxLayout, QWidget

from .editor import cut
from .i18n import bind
from .widgets import button, glyph


def clock(ms):
    minutes, rest = divmod(ms, 60000)
    return f"{minutes:02}:{rest // 1000:02}.{rest % 1000:03}"


def intervals(parts):
    cursor = 0
    for a, b in parts:
        yield cursor, cursor + b - a
        cursor += b - a


def edit_range(parts, start, end, keep):
    # Numeric fields are measured on the edited timeline, not the source.
    spans = list(intervals(parts))
    retained = cut([(0, spans[-1][1])], start, end, keep)
    return [(a + max(left, x) - x, a + min(right, y) - x)
            for (a, _), (x, y) in zip(parts, spans)
            for left, right in retained if left < y and right > x]


class Timeline(QWidget):
    def __init__(self, dialog, colors, player, elapsed, ranges):
        super().__init__(dialog)
        self.colors, self.player, self.elapsed = colors, player, elapsed
        self.parts = []
        self.spans = []
        self.initial = list(ranges or [])
        self.history = []
        self.duration = self.total = self.cursor = self.active = self.selected = 0
        self.seeking = False
        self.setObjectName("timeline")
        self.setFixedHeight(74)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        dialog.content.addWidget(self)
        tools = QHBoxLayout()
        dialog.content.addLayout(tools)

        def icon(name, title, action):
            item = button("", action, "choice", title)
            item.setObjectName(name)
            item.setFixedSize(42, 36)
            item.setIcon(glyph(name, colors["strong"]))
            item.setIconSize(QSize(23, 23))
            bind(item, title, "setAccessibleName")
            tools.addWidget(item)
            return item

        self.blade = icon("blade", "Buradan böl", self.split)
        self.trash = icon("trash", "Parçayı sil", self.delete)
        self.undo_button = icon("undo", "Geri al", self.undo)
        tools.addStretch()
        self.start, self.end = QDoubleSpinBox(), QDoubleSpinBox()
        for caption, field in (("Başlangıç", self.start), ("Bitiş", self.end)):
            field.setDecimals(3)
            field.setRange(0, 0)
            field.setSingleStep(.01)
            field.setSuffix(" s")
            field.setMinimumWidth(103)
            field.setStyleSheet(f"color:{colors['text']};background:{colors['raised']};padding:5px")
            bind(field, caption, "setAccessibleName")
            field.valueChanged.connect(self.update_actions)
            tools.addWidget(button(caption, lambda _, spin=field: spin.setValue(self.cursor / 1000)))
            tools.addWidget(field)
        row = QHBoxLayout()
        dialog.content.addLayout(row)
        self.keep = button("Seçimi tut", lambda: self.change(True))
        self.remove = button("Seçimi sil", lambda: self.change(False))
        row.addWidget(self.keep)
        row.addWidget(self.remove)
        row.addStretch()
        row.addWidget(button("Sıfırla", self.reset, "ghost"))
        self.apply = button("Uygula", dialog.accept, "primary")
        row.addWidget(self.apply)
        for key in ("Delete", "Backspace"):
            shortcut = QShortcut(QKeySequence(key), dialog)
            shortcut.activated.connect(self.delete)
        QShortcut(QKeySequence.StandardKey.Undo, dialog).activated.connect(self.undo)
        self.tick = QTimer(self, interval=16)
        self.tick.timeout.connect(lambda: self.position(player.position()))
        player.durationChanged.connect(self.ready)
        player.mediaStatusChanged.connect(self.status)
        player.positionChanged.connect(self.position)
        player.playbackStateChanged.connect(self.play_state)
        self.update_actions()

    def ready(self, ms):
        if self.parts or ms <= 0:
            return
        self.duration = ms
        parts = [(a, min(b, ms)) for a, b in self.initial if 0 <= a < min(b, ms)]
        self.replace(parts or [(0, ms)], 0, record=False)

    def replace(self, parts, cursor, record=True):
        if record:
            if parts == self.parts:
                return
            self.history = self.history[-49:] + [(self.parts, self.cursor)]
        self.parts = parts
        self.spans = list(intervals(parts))
        self.total = self.spans[-1][1]
        for field in (self.start, self.end):
            field.setMaximum(self.total / 1000)
        self.seek(cursor)

    def seek(self, ms):
        if not self.parts:
            return
        self.player.pause()
        self.cursor = max(0, min(ms, self.total - 1))
        self.active = self.selected = next(i for i, (_, b) in enumerate(self.spans) if self.cursor < b)
        left, right = self.spans[self.selected]
        self.start.setValue(left / 1000)
        self.end.setValue(right / 1000)
        self.jump(self.parts[self.active][0] + self.cursor - left)
        self.update_actions()

    def jump(self, ms):
        self.seeking = True
        try:
            self.player.setPosition(ms)
        finally:
            self.seeking = False

    def status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia and self.parts:
            self.cursor = self.total
            self.active = len(self.parts) - 1
            self.update_actions()

    def play_state(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.tick.start()
        else:
            self.tick.stop()

    def play(self):
        if self.cursor >= self.total - 1:
            self.seek(0)
        self.player.play()

    def position(self, ms):
        if not self.parts or self.seeking or not self.player.isPlaying():
            return
        a, b = self.parts[self.active]
        if ms < a:
            if self.player.position() < a:
                self.jump(a)
            return
        if ms >= b:
            self.cursor = self.spans[self.active][1]
            if self.active + 1 == len(self.parts):
                self.player.pause()
            else:
                self.active += 1
                if self.parts[self.active][0] != b:
                    self.jump(self.parts[self.active][0])
        else:
            self.cursor = self.spans[self.active][0] + ms - a
        self.update_actions()

    def visible_frame(self, stamp):
        if not self.parts or stamp < 0 or not self.player.isPlaying():
            return True
        a, b = self.parts[self.active]
        # The decoder may still deliver buffered frames after crossing a cut.
        return a <= stamp < b

    def update_actions(self):
        self.elapsed.setText(f"{clock(self.cursor)} / {clock(self.total)}")
        self.blade.setEnabled(bool(self.parts) and self.spans[self.active][0] < self.cursor < self.spans[self.active][1])
        self.trash.setEnabled(len(self.parts) > 1)
        self.undo_button.setEnabled(bool(self.history))
        self.apply.setEnabled(bool(self.parts))
        valid = self.start.value() < self.end.value()
        self.keep.setEnabled(valid)
        self.remove.setEnabled(valid and (self.start.value() > 0 or self.end.value() < self.end.maximum()))
        self.update()

    def split(self):
        if self.blade.isEnabled():
            i = self.active
            a, b = self.parts[i]
            at = a + self.cursor - self.spans[i][0]
            self.replace(self.parts[:i] + [(a, at), (at, b)] + self.parts[i + 1:], self.cursor)

    def delete(self):
        if len(self.parts) > 1:
            i = self.selected
            next_index = min(i, len(self.parts) - 2)
            self.replace(self.parts[:i] + self.parts[i + 1:], self.spans[next_index][0])

    def undo(self):
        if self.history:
            self.replace(*self.history.pop(), record=False)

    def reset(self):
        if self.parts:
            self.replace([(0, self.duration)], 0)
            self.seek(0)

    def change(self, keep):
        a, b = round(self.start.value() * 1000), round(self.end.value() * 1000)
        self.replace(edit_range(self.parts, a, b, keep), 0 if keep or b == self.total else a)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.seek(round((event.position().x() - 6) * self.total / max(1, self.width() - 12)))

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.seek(round((event.position().x() - 6) * self.total / max(1, self.width() - 12)))

    def keyPressEvent(self, event):
        if self.parts and event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            delta = -1 if event.key() == Qt.Key.Key_Up else 1
            index = min(len(self.parts) - 1, max(0, self.selected + delta))
            self.seek(self.spans[index][0])
        elif event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            step = 1 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 10
            self.seek(self.cursor + (step if event.key() == Qt.Key.Key_Right else -step))
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        if not self.total:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = self.width() - 12
        scale = width / self.total
        c = self.colors
        p.setPen(QColor(c["muted"]))
        for i in range(41):
            x = 6 + round(width * i / 40)
            p.drawLine(x, 15 if i % 5 else 10, x, 19)
        for i, (a, b) in enumerate(self.spans):
            rect = QRectF(7 + a * scale, 23, max(1, (b-a)*scale - 3), 43)
            selected = i == self.selected
            p.setPen(QPen(QColor(c["strong"] if selected else c["line"]), 1.5))
            p.setBrush(QColor(c["strong"] if selected else c["raised"]))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(QColor(c["ink"] if selected else c["text"]))
            if rect.width() > 22:
                caption = f"{i+1:02}"
                if rect.width() > 137:
                    caption += "   ·   " + clock(b-a)
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, caption)
        x = 6 + round(self.cursor * scale)
        p.setPen(QPen(QColor(c["bg"]), 4))
        p.drawLine(x, 7, x, 70)
        p.setPen(QPen(QColor(c["text"]), 2))
        p.drawLine(x, 5, x, 70)
        p.setBrush(QColor(c["text"]))
        p.drawRoundedRect(QRectF(x-5, 2, 10, 8), 3, 3)
        p.end()
