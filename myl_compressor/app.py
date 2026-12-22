from __future__ import annotations

import os
import queue
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from PySide6.QtCore import (
    QEasingCurve, QEvent, QLibraryInfo, QPropertyAnimation, QRectF, QSettings, QSize, QTimer, QTranslator, Qt, QUrl,
)
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QDialog, QFileDialog, QGraphicsOpacityEffect,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel, QProgressBar, QSizeGrip, QSizePolicy,
    QSlider, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import APP_NAME, COPYRIGHT, VERSION, theme
from .desktop import completion_sound, open_path, system_dark
from .engine import EXTENSIONS, Cancelled, JobError, Result, export, overwrite, prepare
from .preview import show_preview
from .widgets import HeroGraphic, Modal, TitleBar, box, button, choose_paths, glyph, label, repolish


@dataclass(frozen=True)
class Entry:
    source: Path
    relative: Path
    size: int


def readable_size(value):
    if value < 1000:
        return f"{value} B"
    if value < 1_000_000:
        return f"{value / 1000:.3f} KB".replace(".", ",")
    return f"{value / 1_000_000:.2f} MB".replace(".", ",")


class App(QWidget):
    def __init__(self, preferences=None):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(Path(__file__).with_name("app-icon.png"))))
        self.setMinimumSize(890, 655)
        available = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1210, available.width() - 28), min(800, available.height() - 28))
        self.setAcceptDrops(True)
        self.preferences = preferences or QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, "Murat Yalçın", APP_NAME
        )
        self.theme_key = self.preferences.value("appearance/palette", "iris")
        if self.theme_key not in theme.THEMES_BY_KEY:
            self.theme_key = "iris"
        self.appearance = self.preferences.value("appearance/mode", "system")
        self.sound = self.preferences.value("notifications/sound", True, type=bool)
        self.temp = tempfile.TemporaryDirectory(prefix="myl-compressor-")
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="myl")
        self.events = queue.Queue()
        self.entries: dict[str, Entry] = {}
        self.results: dict[str, Result] = {}
        self.details: dict[str, str] = {}
        self.states: dict[str, str] = {}
        self.checked: set[str] = set()
        self.done_overwriting: set[str] = set()
        self.rows: dict[str, int] = {}
        self.generation = 0
        self.cancel = Event()
        self.work_dir = None
        self.output = None
        self.last_input = Path.home()
        self.exporting = False
        self.finished = False
        self.closing = False
        self.cleanup = None
        self.dialogs = []
        self.themed_icons = []
        self.controls = []
        self.overwrite_mode = False
        self.build()
        self.apply_theme()
        self.schedule_timer = QTimer(self, singleShot=True, interval=260)
        self.schedule_timer.timeout.connect(self.start_preview)
        self.poll_timer = QTimer(self, interval=35)
        self.poll_timer.timeout.connect(self.poll)
        self.poll_timer.start()
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)

    def named_button(self, text, action, role="", icon=None, tooltip="", tone="muted"):
        item = button(text, action, role, tooltip)
        if icon:
            self.themed_icons.append((item, icon, tone))
            item.setIconSize(QSize(18, 18))
        return item

    def build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.shell, main = box("", padding=0, spacing=0)
        self.shell.setObjectName("shell")
        layout.addWidget(self.shell)
        self.build_titlebar(main)

        interior = QWidget()
        main.addWidget(interior, 1)
        content = QVBoxLayout(interior)
        content.setContentsMargins(22, 16, 22, 14)
        content.setSpacing(13)
        self.build_hero(content)
        workspace = QHBoxLayout()
        workspace.setSpacing(13)
        content.addLayout(workspace, 1)
        self.build_table(workspace)
        self.build_sidebar(workspace)
        self.build_footer(content)
        self.build_toast()

    def build_titlebar(self, layout):
        title = TitleBar(self.shell, maximizable=True)
        title.setFixedHeight(51)
        row = QHBoxLayout(title)
        row.setContentsMargins(17, 0, 12, 0)
        row.setSpacing(6)
        mark = QLabel()
        mark.setPixmap(self.windowIcon().pixmap(28, 28))
        mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(mark)
        brand = label(APP_NAME, "brand")
        brand.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(brand)
        row.addStretch(1)
        self.sound_button = self.named_button("", self.toggle_sound, "ghost", "sound", "Bildirim sesi")
        row.addWidget(self.sound_button)
        row.addWidget(self.named_button("Ayarlar", self.show_settings, "ghost", "settings"))
        info = self.named_button("", self.show_about, "ghost", "info", "Hakkında")
        info.setAccessibleName("Hakkında")
        row.addWidget(info)
        spacer = QWidget()
        spacer.setFixedWidth(7)
        row.addWidget(spacer)
        for icon, caption, action in (
            ("min", "Simge durumuna küçült", self.showMinimized),
            ("max", "Ekranı kapla / geri yükle", self.toggle_maximize),
            ("close", "Kapat", self.close),
        ):
            control = self.named_button("", action, "close" if icon == "close" else "control", icon, caption)
            control.setFixedWidth(36)
            control.setAccessibleName(caption)
            row.addWidget(control)
            if icon == "max":
                self.max_button = control
        layout.addWidget(title)

    def build_hero(self, layout):
        hero, row = box("", QHBoxLayout, padding=17, spacing=10)
        hero.setObjectName("hero")
        hero.setFixedHeight(168)
        copy = QVBoxLayout()
        copy.setContentsMargins(9, 1, 0, 1)
        copy.setSpacing(3)
        copy.addWidget(label("Dosya sıkıştırma", "title"))
        copy.addWidget(label("PDF ve görselleri çevrimdışı küçültün.", "muted"))
        copy.addStretch(1)
        actions = QHBoxLayout()
        self.add_files_button = self.named_button("Dosya ekle", self.pick_files, "primary", "plus", tone="ink")
        self.add_folder_button = self.named_button("Klasör ekle", self.pick_folder, "", "folder")
        for widget in (self.add_files_button, self.add_folder_button):
            actions.addWidget(widget)
            self.controls.append(widget)
        actions.addStretch(1)
        copy.addLayout(actions)
        row.addLayout(copy, 1)
        self.hero_art = HeroGraphic()
        row.addWidget(self.hero_art, 1)
        layout.addWidget(hero)

    def build_table(self, layout):
        card, left = box("card", padding=15, spacing=8)
        heading = QHBoxLayout()
        heading.addWidget(label("Dosyalar", "section"))
        self.file_count = label("0 dosya", "chip")
        heading.addWidget(self.file_count)
        heading.addStretch(1)
        self.remove_button = self.named_button("Seçileni kaldır", self.remove_selected, "ghost")
        self.clear_button = self.named_button("Temizle", self.clear, "ghost")
        for widget in (self.remove_button, self.clear_button):
            heading.addWidget(widget)
            self.controls.append(widget)
        left.addLayout(heading)

        self.pages = QStackedWidget()
        self.empty, empty = box("drop", padding=18, spacing=8)
        empty.addStretch(1)
        self.drop_icon = QLabel()
        self.drop_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty.addWidget(self.drop_icon)
        text = label("Dosyaları veya klasörü bırakın", "section")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty.addWidget(text)
        note = label("PDF, JPG, PNG, WebP ve diğer görseller", "muted")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty.addWidget(note)
        empty.addStretch(1)
        self.pages.addWidget(self.empty)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["", "Dosya", "Özgün", "Çıktı", "Kazanç", "Durum"])
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(False)
        self.table.setAcceptDrops(False)
        self.table.viewport().setAcceptDrops(False)
        header = self.table.horizontalHeader()
        header.setMinimumSectionSize(28)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col, width in ((0, 32), (2, 88), (3, 94), (4, 69), (5, 129)):
            self.table.setColumnWidth(col, width)
        self.table.horizontalHeaderItem(0).setToolTip("Kaydedilecek dosyaları işaretleyin.")
        for column in range(1, 6):
            self.table.horizontalHeaderItem(column).setTextAlignment(Qt.AlignmentFlag.AlignLeft)
        self.table.itemChanged.connect(self.check_changed)
        self.table.itemSelectionChanged.connect(self.show_details)
        self.table.cellDoubleClicked.connect(lambda _row, col: self.preview() if col != 0 else None)
        self.pages.addWidget(self.table)
        left.addWidget(self.pages, 1)

        footer = QHBoxLayout()
        self.detail = label("", "small")
        self.detail.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.detail.setWordWrap(True)
        footer.addWidget(self.detail, 1)
        self.preview_button = self.named_button("Önizlemeyi aç", self.preview, "ghost")
        self.preview_button.setEnabled(False)
        footer.addWidget(self.preview_button)
        left.addLayout(footer)
        layout.addWidget(card, 1)

    def build_sidebar(self, layout):
        side, column = box("card", padding=16, spacing=8)
        side.setFixedWidth(283)
        column.addWidget(label("Sıkıştırma", "section"))
        row = QHBoxLayout()
        row.addWidget(label("Hedef küçültme", "muted"))
        row.addStretch(1)
        self.percent = label("Otomatik", "annotation")
        row.addWidget(self.percent)
        column.addLayout(row)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 95)
        self.slider.setAccessibleName("Hedef küçültme yüzdesi")
        self.slider.setMinimumHeight(25)
        self.slider.valueChanged.connect(self.slider_changed)
        self.controls.append(self.slider)
        column.addWidget(self.slider)
        ends = QHBoxLayout()
        ends.addWidget(label("1 MB sınırı", "small"))
        ends.addStretch(1)
        ends.addWidget(label("%95", "small"))
        column.addLayout(ends)
        self.raster_box = QCheckBox("Gerekirse PDF’yi görsele dönüştür")
        self.raster_box.setChecked(True)
        self.raster_box.setToolTip("İleri PDF sıkıştırmasında metin seçimi ve arama kaybolabilir.")
        self.raster_box.toggled.connect(self.schedule)
        self.controls.append(self.raster_box)
        column.addWidget(self.raster_box)
        column.addSpacing(4)
        divider, _ = box("divider", padding=0)
        column.addWidget(divider)
        column.addWidget(label("Kaydetme yöntemi", "section"))
        self.copy_mode = self.named_button("Klasöre kopyala", lambda: self.set_overwrite(False), "choice", "folder")
        self.replace_mode = self.named_button("İlgili dosyanın üzerine yaz", lambda: self.set_overwrite(True),
                                              "choice", "file")
        self.save_modes = QButtonGroup(self)
        self.save_modes.setExclusive(True)
        for item in (self.copy_mode, self.replace_mode):
            item.setCheckable(True)
            self.save_modes.addButton(item)
            self.controls.append(item)
            column.addWidget(item)
        self.copy_mode.setChecked(True)
        self.save_hint = label("Yeni kopyalar seçilen çıktı klasörüne kaydedilir.", "small")
        self.save_hint.setWordWrap(True)
        column.addWidget(self.save_hint)
        self.pick_output_button = self.named_button("Çıktı klasörü seç", self.pick_output, "ghost", "folder")
        self.controls.append(self.pick_output_button)
        column.addWidget(self.pick_output_button)
        column.addStretch(1)
        layout.addWidget(side)

    def build_footer(self, layout):
        card, bottom = box("card", padding=0, spacing=0)
        row = QHBoxLayout()
        row.setContentsMargins(15, 9, 11, 9)
        stack = QVBoxLayout()
        stack.setSpacing(2)
        self.status = label("Dosya ekleyerek başlayın.", "brand")
        self.destination = label("Çıktı klasörü seçilmedi", "small")
        self.destination.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        stack.addWidget(self.status)
        stack.addWidget(self.destination)
        row.addLayout(stack, 1)
        self.open_button = self.named_button("Klasörü aç", self.reveal, "ghost", "folder")
        self.open_button.setEnabled(False)
        row.addWidget(self.open_button)
        self.save_button = self.named_button("Çıktıları kaydet", self.save, "primary", "download", tone="ink")
        self.save_button.setEnabled(False)
        row.addWidget(self.save_button)
        self.grip = QSizeGrip(card)
        self.grip.setToolTip("Pencereyi yeniden boyutlandır")
        row.addWidget(self.grip, 0, Qt.AlignmentFlag.AlignBottom)
        bottom.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        bottom.addWidget(self.progress)
        layout.addWidget(card)

    def build_toast(self):
        self.toast, layout = box("toast", padding=13, spacing=3)
        self.toast.setParent(self.shell)
        self.toast.setFixedWidth(340)
        self.toast_title = label("", "brand")
        self.toast_body = label("", "muted")
        self.toast_body.setWordWrap(True)
        row = QHBoxLayout()
        row.addWidget(self.toast_title, 1)
        row.addWidget(self.named_button("", self.dismiss_toast, "ghost", "close", "Bildirimi kapat"))
        layout.addLayout(row)
        layout.addWidget(self.toast_body)
        self.toast.hide()
        self.toast_effect = QGraphicsOpacityEffect(self.toast)
        self.toast.setGraphicsEffect(self.toast_effect)
        self.toast_animation = QPropertyAnimation(self.toast_effect, b"opacity", self)
        self.toast_animation.setDuration(240)
        self.toast_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toast_timer = QTimer(self, singleShot=True, interval=5500)
        self.toast_timer.timeout.connect(self.dismiss_toast)

    def apply_theme(self):
        scheme = QApplication.styleHints().colorScheme()
        dark = self.appearance == "dark" or (self.appearance == "system" and (
            scheme == Qt.ColorScheme.Dark or (scheme == Qt.ColorScheme.Unknown and system_dark())
        ))
        self.colors = theme.colors(theme.THEMES_BY_KEY[self.theme_key], dark)
        self.setPalette(theme.palette(self.colors))
        self.setStyleSheet(theme.stylesheet(self.colors))
        for dialog in self.dialogs:
            dialog.setPalette(self.palette())
            dialog.setStyleSheet(self.styleSheet())
        for widget, name, tone in self.themed_icons:
            widget.setIcon(glyph(name, self.colors[tone]))
        self.sound_icon()
        self.set_max_icon()
        self.drop_icon.setPixmap(glyph("download", self.colors["strong"]).pixmap(39, 39))
        self.hero_art.colors = self.colors
        self.hero_art.update()
        for key in self.rows:
            self.update_row(key)

    def system_theme_changed(self, _scheme):
        if self.appearance == "system":
            self.apply_theme()

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "shell"):
            self.shell.setProperty("maximized", self.isMaximized())
            repolish(self.shell)
            self.grip.setVisible(not self.isMaximized())
            self.set_max_icon()

    def set_max_icon(self):
        self.max_button.setIcon(glyph("restore" if self.isMaximized() else "max", self.colors["muted"]))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "toast"):
            self.place_toast()

    def place_toast(self):
        self.toast.move(max(0, self.shell.width() - self.toast.width() - 27),
                        max(0, self.shell.height() - self.toast.height() - 84))

    def show_toast(self, title, body):
        self.toast_title.setText(title)
        self.toast_body.setText(body)
        self.toast.adjustSize()
        self.place_toast()
        self.toast_animation.stop()
        self.toast_effect.setOpacity(.1)
        self.toast.show()
        self.toast.raise_()
        self.toast_animation.setStartValue(.1)
        self.toast_animation.setEndValue(1.0)
        self.toast_animation.start()
        self.toast_timer.start()

    def dismiss_toast(self):
        self.toast_timer.stop()
        self.toast.hide()

    def dialog(self, title, width=510):
        dialog = Modal(self, title, width)
        dialog.setPalette(self.palette())
        dialog.setStyleSheet(self.styleSheet())
        return dialog

    def show_settings(self):
        dialog = self.dialog("Ayarlar", 665)
        self.dialogs.append(dialog)
        setting_title = label("Görünüm", "section")
        dialog.content.addWidget(setting_title)
        modes = QHBoxLayout()
        modes_group = QButtonGroup(dialog)
        for key, caption in (("system", "Sisteme uy"), ("light", "Açık"), ("dark", "Koyu")):
            choice = button(caption, lambda checked=False, value=key: self.set_appearance(value))
            choice.setCheckable(True)
            choice.setChecked(self.appearance == key)
            modes_group.addButton(choice)
            modes.addWidget(choice)
        dialog.content.addLayout(modes)
        dialog.content.addWidget(label("Renk teması", "section"))
        gallery = QGridLayout()
        gallery.setHorizontalSpacing(8)
        gallery.setVerticalSpacing(8)
        theme_group = QButtonGroup(dialog)
        for index, item in enumerate(theme.THEMES):
            choice = button(item.name, lambda checked=False, key=item.key: self.set_theme(key), "choice")
            choice.setCheckable(True)
            choice.setChecked(self.theme_key == item.key)
            choice.setIcon(self.swatch(item))
            choice.setIconSize(QSize(20, 20))
            choice.setMinimumHeight(49)
            theme_group.addButton(choice)
            gallery.addWidget(choice, index // 3, index % 3)
        dialog.content.addLayout(gallery)
        dialog.content.addWidget(label("Bildirimler", "section"))
        sound = QCheckBox("Kaydetme tamamlandığında ding-dong çal")
        sound.setChecked(self.sound)
        sound.toggled.connect(self.set_sound)
        dialog.content.addWidget(sound)
        dialog.actions(button("Kapat", dialog.accept, "primary"))
        try:
            dialog.exec()
        finally:
            self.dialogs.remove(dialog)
            dialog.deleteLater()

    def swatch(self, item):
        pix = QPixmap(40, 40)
        pix.setDevicePixelRatio(2)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(item.dark))
        p.drawRoundedRect(QRectF(1, 1, 16, 16), 4, 4)
        p.setBrush(QColor(item.light))
        p.drawRoundedRect(QRectF(7, 7, 12, 12), 4, 4)
        p.end()
        return QIcon(pix)

    def set_appearance(self, mode):
        self.appearance = mode
        self.preferences.setValue("appearance/mode", mode)
        self.apply_theme()

    def set_theme(self, key):
        self.theme_key = key
        self.preferences.setValue("appearance/palette", key)
        self.apply_theme()

    def set_sound(self, enabled):
        self.sound = enabled
        self.preferences.setValue("notifications/sound", enabled)
        self.sound_icon()

    def sound_icon(self):
        self.sound_button.setIcon(glyph("sound" if self.sound else "muted", self.colors["muted"]))
        caption = "Bildirim sesi açık" if self.sound else "Bildirim sesi kapalı"
        self.sound_button.setToolTip(caption)
        self.sound_button.setAccessibleName(caption)

    def toggle_sound(self):
        self.set_sound(not self.sound)

    def show_about(self):
        dialog = self.dialog("Hakkında", 460)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(57, 57))
        dialog.content.addWidget(logo)
        dialog.content.addWidget(label(APP_NAME, "section"))
        dialog.content.addWidget(label(f"Sürüm {VERSION} · Taşınabilir masaüstü uygulaması", "muted"))
        dialog.content.addWidget(label(COPYRIGHT, "brand"))
        dialog.content.addWidget(label("Tüm hakları saklıdır.", "small"))
        website = button("Web sitesini aç", lambda: QDesktopServices.openUrl(QUrl("https://www.muratyalcin.com.tr")))
        dialog.actions(website, button("Kapat", dialog.accept, "primary"))
        dialog.exec()
        dialog.deleteLater()

    def dragEnterEvent(self, event):
        if not self.exporting and event.mimeData().hasUrls() and any(u.isLocalFile() for u in event.mimeData().urls()):
            self.empty.setProperty("hovered", True)
            repolish(self.empty)
            event.acceptProposedAction()

    def dragLeaveEvent(self, _event):
        self.empty.setProperty("hovered", False)
        repolish(self.empty)

    def dropEvent(self, event):
        self.dragLeaveEvent(event)
        if not self.exporting:
            self.add_paths(Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile())
            event.acceptProposedAction()

    def pick_files(self):
        patterns = " ".join(f"*{ext}" for ext in sorted(EXTENSIONS))
        picked = choose_paths(self, "Dosya ekle", self.last_input, QFileDialog.FileMode.ExistingFiles,
                              [f"PDF ve görseller ({patterns})", "Tüm dosyalar (*)"])
        if picked:
            self.last_input = Path(picked[0]).parent
            self.add_paths(map(Path, picked))

    def pick_folder(self):
        picked = choose_paths(self, "Klasör ekle", self.last_input, QFileDialog.FileMode.Directory)
        if picked:
            self.last_input = Path(picked[0])
            self.add_paths([self.last_input])

    def add_paths(self, paths):
        before = len(self.entries)
        for path in paths:
            is_folder = path.is_dir()
            if is_folder:
                root = path.resolve()
                candidates = ((Path(folder) / name, Path(root.name)) for folder, _, names in os.walk(root)
                              for name in sorted(names))
            else:
                root = path.parent
                candidates = ((path, Path()),)
            for source, prefix in candidates:
                try:
                    if source.suffix.lower() not in EXTENSIONS or source.is_symlink():
                        continue
                    relative = prefix / source.relative_to(root)
                    source = source.resolve(strict=True)
                    key = os.path.normcase(str(source))
                    if key in self.entries or not source.is_file():
                        continue
                    self.entries[key] = Entry(source, relative, source.stat().st_size)
                    self.checked.add(key)
                except (OSError, ValueError):
                    continue
        if len(self.entries) != before:
            self.rebuild_rows()
            self.schedule()
        else:
            self.show_toast("Yeni dosya eklenmedi", "Desteklenen dosyaları seçin veya zaten listede olup olmadığını kontrol edin.")

    def selected_keys(self):
        return [self.table.item(item.row(), 0).data(Qt.ItemDataRole.UserRole)
                for item in self.table.selectionModel().selectedRows()]

    def remove_selected(self):
        keys = self.selected_keys()
        if not self.exporting and keys:
            for key in keys:
                self.entries.pop(key, None)
                self.checked.discard(key)
            self.rebuild_rows()
            self.schedule()

    def clear(self):
        if not self.exporting and self.entries:
            self.entries.clear()
            self.checked.clear()
            self.rebuild_rows()
            self.schedule()

    def rebuild_rows(self):
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self.rows.clear()
        for row, (key, entry) in enumerate(self.entries.items()):
            self.rows[key] = row
            self.table.insertRow(row)
            check = QTableWidgetItem()
            check.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable)
            check.setData(Qt.ItemDataRole.UserRole, key)
            check.setCheckState(Qt.CheckState.Checked if key in self.checked else Qt.CheckState.Unchecked)
            check.setToolTip("Bu dosyayı kaydet")
            self.table.setItem(row, 0, check)
            for col, text in enumerate((str(entry.relative), readable_size(entry.size), "—", "—", "Bekliyor"), 1):
                self.table.setItem(row, col, QTableWidgetItem(text))
            self.table.item(row, 1).setToolTip(str(entry.source))
        self.table.blockSignals(False)
        self.pages.setCurrentIndex(1 if self.entries else 0)
        self.file_count.setText(f"{len(self.entries)} dosya")

    def check_changed(self, item):
        if item.column() != 0:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if item.checkState() == Qt.CheckState.Checked:
            self.checked.add(key)
        else:
            self.checked.discard(key)
        self.refresh_save()

    def slider_changed(self, value):
        self.percent.setText(f"%{value}" if value else "Otomatik")
        self.schedule()

    def schedule(self, _state=None):
        self.schedule_timer.stop()
        self.cancel.set()
        if self.work_dir is not None:
            self.pool.submit(shutil.rmtree, self.work_dir, ignore_errors=True)
            self.work_dir = None
        self.generation += 1
        self.results.clear()
        self.details.clear()
        self.states.clear()
        self.done_overwriting.clear()
        self.finished = False
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        for key, entry in tuple(self.entries.items()):
            try:
                self.entries[key] = Entry(entry.source, entry.relative, entry.source.stat().st_size)
            except OSError:
                pass
            self.update_row(key)
        self.show_details()
        self.refresh_save()
        if self.entries:
            self.status.setText("Çıktı boyutları hesaplanıyor…")
            self.schedule_timer.start()
        else:
            self.status.setText("Dosya ekleyerek başlayın.")

    def start_preview(self):
        self.cancel = Event()
        self.work_dir = Path(self.temp.name) / str(self.generation)
        self.pool.submit(self.preview_worker, self.generation, self.cancel, self.work_dir,
                         list(self.entries.items()), self.slider.value(), self.raster_box.isChecked())

    def post(self, generation, callback, *args):
        self.events.put((generation, callback, args))

    def preview_worker(self, generation, cancel, directory, entries, reduction, raster):
        for index, (key, entry) in enumerate(entries, 1):
            if cancel.is_set():
                return
            self.post(generation, self.show_working, key)
            scratch = directory / str(index)
            result, error = None, ""
            try:
                scratch.mkdir(parents=True)
                result = prepare(entry.source, scratch, reduction, raster, cancel.is_set)
            except Cancelled:
                return
            except Exception as exc:
                error = str(exc) or "Dosya işlenemedi."
            self.post(generation, self.show_result, key, result, error)
        self.post(generation, self.finish_preview)

    def poll(self):
        for _ in range(40):
            try:
                generation, callback, args = self.events.get_nowait()
            except queue.Empty:
                break
            if generation == self.generation and not self.closing:
                callback(*args)
        if self.closing and self.cleanup.done():
            self.poll_timer.stop()
            self.pool.shutdown(wait=False)
            self.close()
            QApplication.instance().quit()

    def show_working(self, key):
        self.progress.setRange(0, 0)
        self.states[key] = "Ölçülüyor…"
        self.update_row(key)

    def show_result(self, key, result, error):
        if result:
            self.results[key] = result
            self.states[key] = "Hazır" if result.size <= result.target else "Hedefin üzerinde"
            self.details[key] = (f"{result.method} · {result.size:,} bayt · "
                                 f"hedef en çok {result.target:,} bayt.").replace(",", ".")
        else:
            self.states[key] = "Hazırlanamadı"
            self.details[key] = error
        self.update_row(key)
        self.show_details()

    def finish_preview(self):
        self.finished = True
        self.progress.setRange(0, max(1, len(self.entries)))
        self.progress.setValue(len(self.entries))
        self.status.setText(f"{len(self.results)} / {len(self.entries)} dosya 1 MB altında hazır.")
        self.show_details()
        self.refresh_save()

    def update_row(self, key):
        row = self.rows[key]
        entry = self.entries[key]
        result = self.results.get(key)
        state = self.states.get(key, "Bekliyor")
        ready_color = self.colors["success"]
        if state == "Hedefin üzerinde":
            ready_color = self.colors["warning"]
        if state in ("Hazırlanamadı", "Kaydedilemedi"):
            ready_color = self.colors["danger"]
        if state in ("Bekliyor", "Ölçülüyor…", "Kaynak zaten uygun"):
            ready_color = self.colors["muted"]
        original = self.table.item(row, 2)
        original.setText(readable_size(result.original_size if result else entry.size))
        name = self.table.item(row, 1)
        name.setIcon(glyph("pdf" if entry.source.suffix.lower() == ".pdf" else "image", self.colors["strong"]))
        estimate, saving, status = (self.table.item(row, i) for i in (3, 4, 5))
        estimate.setText(readable_size(result.size) if result else "—")
        estimate.setForeground(QColor(self.colors["strong" if result else "muted"]))
        gain = max(0, (1 - result.size / result.original_size) * 100) if result else 0
        saving.setText(f"%{gain:.1f}".replace(".", ",") if result else "—")
        status.setText(state)
        status.setToolTip(self.details.get(key, state))
        status.setForeground(QColor(ready_color))

    def show_details(self):
        keys = self.selected_keys()
        key = keys[0] if len(keys) == 1 else None
        self.preview_button.setEnabled(self.finished and key in self.results and not self.exporting)
        message = self.details.get(key, "İşaretli dosyalar kaydedilir." if self.entries else "")
        self.detail.setText(message)
        self.detail.setToolTip(message)

    def preview(self):
        keys = self.selected_keys()
        if not self.finished or self.exporting or len(keys) != 1 or keys[0] not in self.results:
            return
        result = self.results[keys[0]]
        try:
            show_preview(self, result)
        except (OSError, RuntimeError, ValueError) as exc:
            self.show_toast("Önizleme açılamadı", str(exc))

    def set_overwrite(self, enabled):
        self.overwrite_mode = enabled
        self.save_hint.setText(
            "İşaretli dosyalar kendi konumlarında değiştirilir." if enabled else
            "Yeni kopyalar seçilen çıktı klasörüne kaydedilir."
        )
        self.save_button.setText("Üzerine yaz" if enabled else "Çıktıları kaydet")
        self.pick_output_button.setVisible(not enabled)
        self.open_button.setVisible(not enabled)
        self.update_destination()
        self.refresh_save()

    def update_destination(self):
        if self.overwrite_mode:
            shown, full = "Kaydetme konumu · özgün dosyalar", ""
        else:
            full = str(self.output) if self.output else "Çıktı klasörü seçilmedi"
            shown = full if len(full) < 77 else f"…{full[-75:]}"
        self.destination.setText(shown)
        self.destination.setToolTip(full)
        self.open_button.setEnabled(self.output is not None)

    def pick_output(self):
        picked = choose_paths(self, "Çıktı klasörü", self.output or self.last_input, QFileDialog.FileMode.Directory)
        if picked:
            self.output = Path(picked[0])
            self.update_destination()

    def reveal(self):
        if self.output:
            try:
                open_path(self.output)
            except OSError as exc:
                self.show_toast("Çıktı klasörü açılamadı", str(exc))

    def save_keys(self):
        return [key for key in self.results if key in self.checked and key not in self.done_overwriting]

    def refresh_save(self):
        self.save_button.setEnabled(self.finished and not self.exporting and bool(self.save_keys()))

    def confirm_overwrite(self, count):
        dialog = self.dialog("Dosyaların üzerine yaz", 480)
        dialog.content.addWidget(label(f"{count} dosya değiştirilecek", "section"))
        note = label("İşaretli dosyaların sıkıştırılmış sürümleri özgün dosyaların yerine geçecek. "
                     "Bu işlem uygulamadan geri alınamaz.", "muted")
        note.setWordWrap(True)
        dialog.content.addWidget(note)
        cancel = button("Vazgeç", dialog.reject)
        cancel.setAutoDefault(False)
        confirm = button("Üzerine yaz", dialog.accept, "danger")
        confirm.setAutoDefault(False)
        dialog.actions(cancel, confirm)
        cancel.setFocus()
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        return accepted

    def save(self):
        keys = self.save_keys()
        if self.exporting or not self.finished or not keys:
            return
        if self.overwrite_mode:
            changing = sum(self.results[key].method != "Özgün kopya" for key in keys)
            if changing and not self.confirm_overwrite(changing):
                return
        elif self.output is None:
            self.pick_output()
            if self.output is None:
                return
        self.exporting = True
        for widget in self.controls:
            widget.setEnabled(False)
        self.table.setEnabled(False)
        self.refresh_save()
        self.show_details()
        self.status.setText("Dosyalar kaydediliyor…")
        self.progress.setRange(0, len(keys))
        self.progress.setValue(0)
        jobs = [(key, self.entries[key], self.results[key]) for key in keys]
        self.pool.submit(self.export_worker, self.generation, self.output, self.overwrite_mode, jobs)

    def export_worker(self, generation, output, in_place, jobs):
        saved = failed = unchanged = 0
        for index, (key, entry, result) in enumerate(jobs, 1):
            try:
                if in_place:
                    changed = overwrite(result)
                    state = "Üzerine yazıldı" if changed else "Kaynak zaten uygun"
                    destination = result.source
                    saved += int(changed)
                    unchanged += int(not changed)
                else:
                    destination = export(result, output, entry.relative)
                    state = "Kaydedildi"
                    saved += 1
                detail = str(destination)
            except (JobError, OSError) as exc:
                state, detail = "Kaydedilemedi", str(exc)
                failed += 1
            self.post(generation, self.show_saved, key, index, state, detail, in_place)
        self.post(generation, self.finish_export, saved, failed, unchanged)

    def show_saved(self, key, index, state, detail, in_place):
        self.states[key] = state
        self.details[key] = detail
        if in_place and state != "Kaydedilemedi":
            self.done_overwriting.add(key)
        self.progress.setValue(index)
        self.update_row(key)
        self.show_details()

    def finish_export(self, saved, failed, unchanged):
        self.exporting = False
        for widget in self.controls:
            widget.setEnabled(True)
        self.table.setEnabled(True)
        self.refresh_save()
        self.show_details()
        title = f"İşlem bitti · {saved} dosya kaydedildi"
        detail = []
        if failed:
            detail.append(f"{failed} dosya kaydedilemedi.")
        if unchanged:
            detail.append(f"{unchanged} dosya zaten sınır içindeydi.")
        self.status.setText(title)
        self.show_toast(title, " ".join(detail) or "Tüm çıktılar 1 MB sınırının altında.")
        if self.sound:
            self.pool.submit(self.play_sound, self.generation)

    def play_sound(self, generation):
        if not completion_sound(Path(self.temp.name) / "ding-dong.wav"):
            self.post(generation, QApplication.beep)

    def closeEvent(self, event):
        if self.exporting:
            self.show_toast("Kaydetme sürüyor", "Dosyalar kaydedildikten sonra pencereyi kapatabilirsiniz.")
            event.ignore()
        elif not self.closing:
            self.closing = True
            self.schedule_timer.stop()
            self.cancel.set()
            self.cleanup = self.pool.submit(self.temp.cleanup)
            self.hide()
            event.ignore()
        else:
            event.accept()


def main():
    app = QApplication([])
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    translation = QTranslator(app)
    if translation.load("qtbase_tr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translation)
    window = App()
    window.show()
    return app.exec()
