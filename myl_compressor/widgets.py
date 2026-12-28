from __future__ import annotations

import os
import sys

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QBrush, QConicalGradient, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTreeView, QVBoxLayout, QWidget,
)
from .i18n import bind, tr


def label(text="", role=""):
    widget = QLabel()
    bind(widget, text)
    widget.setProperty("role", role)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def box(role, direction=QVBoxLayout, padding=16, spacing=10):
    frame = QFrame()
    frame.setProperty("role", role)
    layout = direction(frame)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(spacing)
    return frame, layout


def button(text, action, role="", tooltip=""):
    widget = QPushButton()
    bind(widget, text)
    widget.setProperty("role", role)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    bind(widget, tooltip, "setToolTip")
    widget.clicked.connect(action)
    return widget


def repolish(widget):
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


class ThemedCombo(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("role", "picker")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(34)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = self.palette().buttonText().color()
        color.setAlpha(210 if self.isEnabled() else 100)
        p.setPen(QPen(color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        x = 17 if self.isRightToLeft() else self.width() - 17
        y = self.height() / 2
        p.drawLine(QPointF(x - 4, y - 2), QPointF(x, y + 2))
        p.drawLine(QPointF(x, y + 2), QPointF(x + 4, y - 2))
        p.end()


class NeonBorder(QWidget):
    """Paint an animated rainbow stroke without intercepting clicks."""
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.angle = 0
        self.timer = QTimer(self, interval=45)
        self.timer.timeout.connect(self.advance)
        self.hide()

    def set_active(self, active):
        self.setVisible(active)
        if active and self.isVisible():
            self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def advance(self):
        self.angle = (self.angle + 2) % 360
        w, h = self.width(), self.height()
        for area in ((0, 0, w, 23), (0, h - 23, w, 23), (0, 0, 23, h), (w - 23, 0, 23, h)):
            self.update(*area)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        border = QRectF(self.rect()).adjusted(1.4, 1.4, -1.4, -1.4)
        radius = 0 if self.window().isMaximized() else 16
        hues = ["#fa4ca4", "#a574ff", "#4c98ff", "#11deee", "#65f6a1", "#ffd468", "#ff795c", "#fa4ca4"]
        for width, alpha in ((12, 25), (6, 85), (2, 255)):
            sweep = QConicalGradient(border.center(), self.angle)
            for index, hue in enumerate(hues):
                color = QColor(hue)
                color.setAlpha(alpha)
                sweep.setColorAt(index / (len(hues) - 1), color)
            p.setPen(QPen(QBrush(sweep), width))
            p.drawRoundedRect(border, radius, radius)
        p.end()


def glyph(name, color):
    pix = QPixmap(40, 40)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.GlobalColor.transparent)
    pen = QPen(QColor(color), 1.55, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(pen)

    def line(*points):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    if name == "blade":
        p.translate(10, 10)
        p.rotate(-35)
        line((-8, -5), (8, -5), (8, -2), (6.5, -2), (6.5, 2), (8, 2),
             (8, 5), (-8, 5), (-8, 2), (-6.5, 2), (-6.5, -2), (-8, -2), (-8, -5))
        line((-4, 0), (-1.5, 0))
        line((1.5, 0), (4, 0))
        p.drawEllipse(QPointF(0, 0), 1.5, 1.5)
    elif name == "trash":
        line((3, 5), (17, 5))
        line((7, 5), (8, 2.5), (12, 2.5), (13, 5))
        line((5, 6), (6, 17), (14, 17), (15, 6))
        for x in (8.5, 11.5):
            line((x, 8), (x, 14))
    elif name == "undo":
        line((7, 3), (3, 7), (7, 11))
        line((3, 7), (12, 7))
        p.drawArc(QRectF(7, 7, 10, 10), 90*16, -180*16)
        line((12, 17), (8, 17))
    elif name == "cut":
        for y in (5, 15):
            p.drawEllipse(QPointF(5, y), 2.5, 2.5)
        line((7, 6.5), (17, 16))
        line((7, 13.5), (17, 4))
    elif name == "wave":
        for x, height in enumerate((2, 5, 8, 4, 6, 2)):
            line((2.5 + 3*x, 10-height), (2.5 + 3*x, 10+height))
    elif name == "plus":
        line((10, 4), (10, 16))
        line((4, 10), (16, 10))
    elif name == "folder":
        line((2.8, 5), (8, 5), (10, 7), (17.2, 7), (17.2, 15.5), (2.8, 15.5), (2.8, 5))
    elif name in ("file", "pdf", "image"):
        line((5, 2.5), (12, 2.5), (15.5, 6), (15.5, 17.3), (5, 17.3), (5, 2.5))
        line((12, 2.5), (12, 6), (15.5, 6))
        if name == "image":
            line((6.8, 14.7), (9.5, 11), (11, 13), (12.6, 12), (14, 14.7))
        else:
            line((7.6, 10), (13, 10))
            line((7.6, 13.4), (13, 13.4))
    elif name == "external":
        line((8, 4), (3, 4), (3, 17), (16, 17), (16, 12))
        line((9, 11), (17, 3))
        line((11, 3), (17, 3), (17, 9))
    elif name == "refresh":
        p.drawArc(QRectF(3, 3, 14, 14), 30*16, 150*16)
        p.drawArc(QRectF(3, 3, 14, 14), 210*16, 150*16)
        line((12, 6.5), (16.5, 6.5), (16.5, 2))
        line((8, 13.5), (3.5, 13.5), (3.5, 18))
    elif name == "download":
        line((10, 3), (10, 12), (6.5, 8.5))
        line((10, 12), (13.5, 8.5))
        line((4, 13), (4, 16), (16, 16), (16, 13))
    elif name == "check":
        line((4.2, 10.1), (8.1, 14.1), (16.1, 5.8))
    elif name in ("sound", "muted"):
        line((3, 8), (6.5, 8), (10, 5), (10, 15), (6.5, 12), (3, 12), (3, 8))
        if name == "sound":
            p.drawArc(QRectF(8, 5.5, 7.5, 9), -54 * 16, 108 * 16)
            p.drawArc(QRectF(6.5, 2.5, 12, 15), -54 * 16, 108 * 16)
        else:
            line((13, 8), (17, 12))
            line((13, 12), (17, 8))
    elif name == "settings":
        for x, knob in ((5, 7), (10, 13), (15, 9)):
            line((x, 3), (x, knob - 2))
            line((x, knob + 2), (x, 17))
            p.drawEllipse(QPointF(x, knob), 1.75, 1.75)
    elif name == "info":
        p.drawEllipse(QPointF(10, 10), 7, 7)
        p.drawPoint(QPointF(10, 6.3))
        line((10, 9), (10, 13.7))
    elif name == "close":
        line((5.5, 5.5), (14.5, 14.5))
        line((14.5, 5.5), (5.5, 14.5))
    elif name == "min":
        line((5.2, 10), (14.8, 10))
    elif name == "restore":
        p.drawRect(QRectF(5.2, 8, 7.8, 7.4))
        line((8, 5.2), (15.8, 5.2), (15.8, 12.5))
    elif name == "max":
        p.drawRoundedRect(QRectF(5.1, 5.1, 9.8, 9.8), .8, .8)
    elif name == "lock":
        p.drawRoundedRect(QRectF(5, 8.5, 10, 7.5), 1.5, 1.5)
        p.drawArc(QRectF(7, 3.5, 6, 8), 0, 180 * 16)
    p.end()
    return QIcon(pix)


class TitleBar(QFrame):
    def __init__(self, parent, maximizable=False):
        super().__init__(parent)
        self.setObjectName("titlebar")
        self.maximizable = maximizable
        self.drag_offset = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            window = self.window()
            handle = window.windowHandle()
            if handle and handle.startSystemMove():
                event.accept()
                return
            self.drag_offset = event.globalPosition().toPoint() - window.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and not self.window().isMaximized():
            self.window().move(event.globalPosition().toPoint() - self.drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.maximizable and event.button() == Qt.MouseButton.LeftButton:
            self.window().toggle_maximize()
        super().mouseDoubleClickEvent(event)


class Modal(QDialog):
    def __init__(self, parent, title, width=510):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        bind(self, title, "setWindowTitle")
        self.resize(width, 1)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        surface, panel = box("card", padding=0, spacing=0)
        outer.addWidget(surface)
        header = TitleBar(surface)
        row = QHBoxLayout(header)
        row.setContentsMargins(20, 9, 9, 9)
        heading = label(title, "brand")
        heading.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(heading, 1)
        close = button("", self.reject, "close", "Kapat")
        close.setIcon(glyph("close", parent.colors["muted"]))
        close.setFixedWidth(38)
        bind(close, "Kapat", "setAccessibleName")
        row.addWidget(close)
        panel.addWidget(header)
        body = QWidget()
        self.content = QVBoxLayout(body)
        self.content.setContentsMargins(22, 19, 22, 20)
        self.content.setSpacing(12)
        panel.addWidget(body)

    def actions(self, *buttons):
        row = QHBoxLayout()
        row.addStretch(1)
        for widget in buttons:
            row.addWidget(widget)
        self.content.addLayout(row)


def choose_paths(parent, title, initial, mode, filters=None):
    if sys.platform == "darwin" and os.environ.get("APP_SANDBOX_CONTAINER_ID"):
        if mode == QFileDialog.FileMode.Directory:
            chosen = QFileDialog.getExistingDirectory(parent, tr(title), str(initial))
            return [chosen] if chosen else []
        files, _selected_filter = QFileDialog.getOpenFileNames(parent, tr(title), str(initial),
                                                               ";;".join(filters or []))
        return files
    dialog = Modal(parent, title, width=820)
    chooser = QFileDialog(dialog, tr(title), str(initial))
    chooser.setOption(QFileDialog.Option.DontUseNativeDialog)
    chooser.setWindowFlags(Qt.WindowType.Widget)
    chooser.setFileMode(mode)
    dialog.setMinimumSize(700, 480)
    chooser.setSizeGripEnabled(False)
    if mode == QFileDialog.FileMode.Directory:
        chooser.setOption(QFileDialog.Option.ShowDirsOnly)
    for key, caption in (
        (QFileDialog.DialogLabel.LookIn, "Konum:"),
        (QFileDialog.DialogLabel.FileName, "Klasör:" if mode == QFileDialog.FileMode.Directory else "Dosya adı:"),
        (QFileDialog.DialogLabel.FileType, "Dosya türü:"),
        (QFileDialog.DialogLabel.Accept, "Seç" if mode == QFileDialog.FileMode.Directory else "Aç"),
        (QFileDialog.DialogLabel.Reject, "Vazgeç"),
    ):
        chooser.setLabelText(key, tr(caption))
    if filters:
        chooser.setNameFilters(filters)
    tree = chooser.findChild(QTreeView, "treeView")
    if tree is not None:
        header = tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in (1, 2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
    chooser.accepted.connect(dialog.accept)
    chooser.rejected.connect(dialog.reject)
    dialog.content.addWidget(chooser)
    return chooser.selectedFiles() if dialog.exec() == QDialog.DialogCode.Accepted else []


class HeroGraphic(QWidget):
    audio = False
    photo = False

    def __init__(self):
        super().__init__()
        self.colors = {}
        self.setMinimumWidth(295)
        self.setMaximumWidth(440)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _event):
        if not self.colors:
            return
        c = self.colors
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width() / 2 - 147, self.height() / 2 - 79)
        accent = QColor(c["strong"])
        secondary = QColor(c["secondary"])

        def tint(color, alpha):
            copy = QColor(color)
            copy.setAlpha(alpha)
            return copy

        if self.photo:
            for offset, angle, color in ((-39, -13, c["banner_end"]), (38, 11, c["banner_mid"]), (0, -3, c["banner_start"])):
                p.save()
                p.translate(147 + offset, 79)
                p.rotate(angle)
                p.setPen(QPen(QColor("#ffffff"), 1.4))
                p.setBrush(QColor(color))
                p.drawRoundedRect(QRectF(-53, -38, 106, 76), 10, 10)
                p.setBrush(QColor("#ffcaab"))
                p.drawEllipse(QPointF(22, -15), 9, 9)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#f4f2ff"))
                hills = QPainterPath(QPointF(-45, 29))
                for x, y in ((-16, -13), (5, 14), (18, 2), (45, 29)):
                    hills.lineTo(x, y)
                p.drawPath(hills)
                p.restore()
            return
        if self.audio:
            heights = (3, 6, 10, 7, 18, 14, 27, 37, 19, 11, 21, 13, 7, 17, 24, 10, 4)
            for direction in (-1, 1):
                for i, height in enumerate(heights):
                    x = 147 + direction * (47 + 6*i)
                    p.setPen(QPen(tint(QColor("white"), 240 - i*10), 3.3, Qt.PenStyle.SolidLine,
                                  Qt.PenCapStyle.RoundCap))
                    p.drawLine(QPointF(x, 79-height), QPointF(x, 79+height))
            p.setPen(QPen(tint(QColor("white"), 90), 1))
            p.setBrush(tint(QColor("white"), 35))
            p.drawEllipse(QPointF(147, 79), 38, 38)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("white"))
            p.drawEllipse(QPointF(147, 79), 30, 30)
            p.setBrush(QColor(c["banner_mid"]))
            play = QPainterPath(QPointF(140, 67))
            play.lineTo(159, 79)
            play.lineTo(140, 91)
            play.closeSubpath()
            p.drawPath(play)
            return
        p.translate(34, 18)
        p.scale(.77, .77)
        accent, secondary = QColor("#ebe6ff"), QColor("#ffffff")
        for y in range(12, 154, 15):
            for x in range(4, 293, 15):
                p.setPen(QPen(tint(accent, 62), 1.8))
                p.drawPoint(QPointF(x, y))
        for radius in (45, 64, 81):
            p.setPen(QPen(tint(accent, 58), 1))
            p.drawEllipse(QPointF(184, 81), radius, radius)
        for x, y, width, height, angle, outline in (
            (85, 81, 73, 103, -16, accent), (125, 80, 68, 96, -5, secondary),
            (183, 82, 67, 92, 10, accent),
        ):
            p.save()
            p.translate(x, y)
            p.rotate(angle)
            card = QRectF(-width / 2, -height / 2, width, height)
            background = QLinearGradient(card.topLeft(), card.bottomRight())
            background.setColorAt(0, QColor(c["raised"]))
            background.setColorAt(1, QColor(c["hero"]))
            p.setPen(QPen(tint(outline, 145), 1))
            p.setBrush(background)
            p.drawRoundedRect(card, 10, 10)
            p.setPen(QPen(tint(outline, 200), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for index, length in enumerate((28, 38, 27)):
                offset = -9 + index * 11
                p.drawLine(QPointF(-19, offset), QPointF(-19 + length, offset))
            p.setBrush(tint(outline, 44))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(QRectF(-20, -31, 19, 10), 3, 3)
            p.restore()
        p.setBrush(QColor(c["strong"]))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(210, 92, 51, 44), 13, 13)
        p.setPen(QPen(QColor(c["ink"]), 2.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        path = QPainterPath(QPointF(226, 114))
        path.lineTo(233, 121)
        path.lineTo(245, 108)
        p.drawPath(path)
        p.end()
