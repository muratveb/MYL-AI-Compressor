from __future__ import annotations

import os
import queue
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from PySide6.QtCore import (
    QByteArray, QEasingCurve, QEvent, QLibraryInfo, QPropertyAnimation, QRectF, QSettings, QSignalBlocker,
    QSize, QTimer, QTranslator, Qt, QUrl,
)
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPixmap, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QDialog, QFileDialog, QGraphicsOpacityEffect,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel, QProgressBar, QSizeGrip, QSizePolicy,
    QScrollArea, QSlider, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import APP_NAME, COPYRIGHT, REPO, VERSION, theme
from .analysis import inspect_file
from .office import OFFICE
from .edit_audio import audio_slider, GAIN, RATES
from .editor import edit_video, inspect_clip
from .media_compression import VIDEO, compress_media, inspect_compression, media_target
from .video import VIDEO_OUTPUTS, convert_video, inspect_video
from .audio import DEMUXERS, OUTPUTS, convert_audio, inspect_audio
from .conversion import FORMATS, Converted, convert
from .desktop import completion_sound, open_path, system_dark
from .engine import EXTENSIONS, Cancelled, JobError, Result, export, fingerprint, overwrite, prepare, target_size
from .i18n import LANGUAGES, bind, default_language, direction_for, message, render, retranslate, set_language, tr
from .images import HEIF_EXTENSIONS
from .preview import show_preview, show_original
from .widgets import HeroGraphic, Modal, NeonBorder, ThemedCombo, TitleBar, box, button, choose_paths, glyph, label, repolish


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


def usable_folder(folder):
    try:
        return folder is not None and folder.is_dir() and os.access(folder, os.W_OK | os.X_OK)
    except OSError:
        return False


COMPRESS, DOCUMENTS, MEDIA, EDIT = range(4)
TOOL_IDS = ("compress", "documents", "media", "editor")
TOOLS = (
    ("Sıkıştırma", "pdf", "Dosya sıkıştırma", "PDF · JPEG · PNG · WebP · MP3 · WAV · MP4 · MOV · MKV", "PDF · JPG · PNG · MP3 · MP4"),
    ("Format dönüştürme", "image", "Fotoğraf ve belge", "PDF → Word · Excel · JPEG · PNG · GIF     /     HEIC · JPG · PNG → PDF", "PDF · HEIC · JPG · PNG · WebP · AVIF · TIFF"),
    ("Video ve Ses", "wave", "Ses ve video dönüştür", "Video ve ses formatlarını değiştirin veya videodan ses çıkarın.", "MP4 · MOV · MKV · WebM · AVI · MP3 · WAV · FLAC"),
    ("Video düzenleme", "cut", "Video düzenleme", "İşaretli videolar sırayla tek MP4 dosyasına kaydedilir.", "MP4 · MOV · MKV · WebM · AVI · M4V · 3GP"),
)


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
        stored_language = self.preferences.value("appearance/language", "system")
        self.language = default_language(stored_language)
        set_language(self.language)
        self.setLayoutDirection(direction_for(self.language))
        self.translation = QTranslator(self)
        self.install_qt_translation()
        self.neon_enabled = self.preferences.value("appearance/neon", True, type=bool)
        self.theme_key = self.preferences.value("appearance/palette", "iris")
        if self.theme_key not in theme.THEMES_BY_KEY:
            self.theme_key = "iris"
        self.appearance = self.preferences.value("appearance/mode", "system")
        self.sound = self.preferences.value("notifications/sound", True, type=bool)
        self.temp = tempfile.TemporaryDirectory(prefix="myl-compressor-")
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="myl")
        self.events = queue.Queue()
        self.entries: dict[str, Entry] = {}
        self.results: dict[str, Result | Converted] = {}
        self.valid: dict[str, tuple] = {}
        self.analysed = False
        self.details = {}
        self.states: dict[str, str] = {}
        self.checked: set[str] = set()
        self.done_overwriting: set[str] = set()
        self.saved_to = set()
        self.rows: dict[str, int] = {}
        self.generation = 0
        self.resume_generation = None
        self.cancel = Event()
        self.work_dir = None
        self.output = None
        self.output_access = None
        self.output_missing = False
        self.use_bookmarks = sys.platform == "darwin" and bool(os.environ.get("APP_SANDBOX_CONTAINER_ID"))
        self.last_input = Path.home()
        self.exporting = False
        self.finished = False
        self.closing = False
        self.updater = None
        self.cleanup = None
        self.dialogs = []
        self.themed_icons = []
        self.controls = []
        self.overwrite_mode = False
        self.tool = COMPRESS
        self.queues = {}
        self.cuts = {}
        self.build()
        self.restore_output()
        self.apply_theme()
        self.schedule_timer = QTimer(self, singleShot=True, interval=260)
        self.schedule_timer.timeout.connect(self.start_preview)
        self.poll_timer = QTimer(self, interval=35)
        self.poll_timer.timeout.connect(self.poll)
        self.poll_timer.start()
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        if self.output_missing:
            QTimer.singleShot(0, self.require_output)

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
        content.setSpacing(10)
        tabs = QHBoxLayout()
        tabs.setSpacing(8)
        self.tabs = QButtonGroup(self)
        for index, (caption, icon, *_) in enumerate(TOOLS):
            tab = self.named_button(caption, lambda checked=False, i=index: self.switch_tool(i),
                                    "toolTab", icon, tone="strong")
            tab.setCheckable(True)
            tab.setChecked(index == COMPRESS)
            self.tabs.addButton(tab, index)
            self.controls.append(tab)
            tabs.addWidget(tab, 1)
        content.addLayout(tabs)
        self.build_hero(content)
        workspace = QHBoxLayout()
        workspace.setSpacing(13)
        content.addLayout(workspace, 1)
        self.build_table(workspace)
        self.build_sidebar(workspace)
        self.build_footer(content)
        self.build_utility_line(content)
        self.build_toast()
        self.neon = NeonBorder(self.shell)
        self.neon.setGeometry(self.shell.rect())
        self.neon.set_active(self.neon_enabled)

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
        self.info_button = info = self.named_button("", self.show_about, "ghost", "info", "Hakkında")
        bind(info, "Hakkında", "setAccessibleName")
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
            bind(control, caption, "setAccessibleName")
            row.addWidget(control)
            if icon == "max":
                self.max_button = control
        layout.addWidget(title)

    def build_hero(self, layout):
        hero, row = box("", QHBoxLayout, padding=12, spacing=10)
        hero.setObjectName("hero")
        hero.setFixedHeight(140)
        copy = QVBoxLayout()
        copy.setContentsMargins(9, 1, 0, 1)
        copy.setSpacing(3)
        self.headline = label(TOOLS[COMPRESS][2], "title")
        self.subtitle = label(TOOLS[COMPRESS][3], "muted")
        copy.addWidget(self.headline)
        copy.addWidget(self.subtitle)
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
        self.file_note = note = label(TOOLS[COMPRESS][4], "muted")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty.addWidget(note)
        empty.addStretch(1)
        self.pages.addWidget(self.empty)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([tr(x) for x in ("", "Dosya", "Özgün", "Çıktı", "Kazanç", "Durum")])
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
        side, outer = box("card", padding=6, spacing=0)
        side.setFixedWidth(302)
        self.options_scroll = QScrollArea()
        self.options_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.options_scroll.setWidgetResizable(True)
        self.options_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.options_scroll.viewport().setAutoFillBackground(False)
        panel, column = box("", padding=8, spacing=6)
        self.options_scroll.setWidget(panel)
        panel.setAutoFillBackground(False)
        outer.addWidget(self.options_scroll)
        column.addWidget(label("İşlem", "section"))
        self.edit_panel, edit = box("", padding=0, spacing=6)
        column.addWidget(self.edit_panel)
        self.edit_panel.hide()
        self.edit_clip_button = self.named_button("Klip düzenle", self.edit_clip, "choice", "cut")
        edit.addWidget(self.edit_clip_button)
        order = QHBoxLayout()
        self.move_up = self.named_button("↑", lambda: self.move_clip(-1), "ghost", tooltip="Önceki")
        self.move_down = self.named_button("↓", lambda: self.move_clip(1), "ghost", tooltip="Sonraki")
        for control in (self.move_up, self.move_down):
            order.addWidget(control)
        edit.addLayout(order)
        self.edit_summary = label("", "small")
        self.edit_summary.setWordWrap(True)
        edit.addWidget(self.edit_summary)
        self.edit_gain = audio_slider(edit, "Ses yükseltme", GAIN, "dB", 0)
        self.edit_quality = audio_slider(edit, "Ses kalitesi", RATES, "kbps", 2)
        for slider in (self.edit_gain, self.edit_quality):
            self.controls.append(slider)
            slider.valueChanged.connect(self.schedule)
        self.audio_panel, audio = box("", padding=0, spacing=8)
        column.addWidget(self.audio_panel)
        self.audio_panel.hide()
        audio.addWidget(label("Çıktı formatı", "muted"))
        self.audio_format = ThemedCombo()
        self.audio_format.addItems(OUTPUTS)
        self.audio_format.insertSeparator(self.audio_format.count())
        self.audio_format.addItems(VIDEO_OUTPUTS)
        bind(self.audio_format, "Çıktı formatı", "setAccessibleName")
        audio.addWidget(self.audio_format)
        self.quality_label = label("Bit hızı", "muted")
        audio.addWidget(self.quality_label)
        self.bitrate = ThemedCombo()
        for rate in (128, 192, 256, 320):
            self.bitrate.addItem(f"{rate} kbps", rate)
        self.bitrate.setCurrentIndex(1)
        bind(self.bitrate, "Bit hızı", "setAccessibleName")
        audio.addWidget(self.bitrate)
        self.media_hint = hint = label("İlk ses kanalı kullanılır. Kaynak dosya korunur.", "small")
        hint.setWordWrap(True)
        audio.addWidget(hint)
        self.controls.extend((self.audio_format, self.bitrate))
        self.audio_format.currentIndexChanged.connect(self.audio_changed)
        self.bitrate.currentIndexChanged.connect(self.schedule)
        self.document_panel, options = box("", padding=0, spacing=8)
        column.addWidget(self.document_panel)
        self.format_label = label("Çıktı formatı", "muted")
        options.addWidget(self.format_label)
        self.format_label.hide()
        self.format_box = ThemedCombo()
        self.format_box.addItems(FORMATS)
        bind(self.format_box, "Çıktı formatı", "setAccessibleName")
        self.format_box.currentIndexChanged.connect(self.format_changed)
        self.format_box.hide()
        self.controls.append(self.format_box)
        options.addWidget(self.format_box)
        row = QHBoxLayout()
        row.addWidget(label("Hedef küçültme", "muted"))
        row.addStretch(1)
        self.percent = label("1 MB sınırı", "annotation")
        row.addWidget(self.percent)
        options.addLayout(row)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 95)
        bind(self.slider, "Hedef küçültme yüzdesi", "setAccessibleName")
        self.slider.setMinimumHeight(25)
        self.slider.valueChanged.connect(self.slider_changed)
        self.controls.append(self.slider)
        options.addWidget(self.slider)
        ends = QHBoxLayout()
        self.limit_button = self.named_button("1 MB sınırı", lambda: self.slider.setValue(0), "ghost")
        self.controls.append(self.limit_button)
        self.limit_button.hide()
        self.default_target = "1 MB sınırı"
        self.slider_minimum = label("1 MB sınırı", "small")
        ends.addWidget(self.slider_minimum)
        ends.addWidget(self.limit_button)
        ends.addStretch(1)
        ends.addWidget(label("%95", "small"))
        options.addLayout(ends)
        self.raster_box = QCheckBox()
        bind(self.raster_box, "Gerekirse PDF’yi görsele dönüştür")
        self.raster_box.setChecked(True)
        bind(self.raster_box, "İleri PDF sıkıştırmasında metin seçimi ve arama kaybolabilir.", "setToolTip")
        self.raster_box.toggled.connect(self.schedule)
        self.controls.append(self.raster_box)
        options.addWidget(self.raster_box)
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
        row.setSpacing(10)
        stack = QVBoxLayout()
        stack.setSpacing(2)
        self.status = label("Dosya ekleyerek başlayın.", "brand")
        self.destination = label("Çıktı klasörü seçilmedi", "small")
        self.destination.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        stack.addWidget(self.status)
        stack.addWidget(self.destination)
        row.addLayout(stack, 1)
        self.open_button = self.named_button("Çıktı klasörünü aç", self.reveal, "choice", "folder")
        self.open_button.setEnabled(False)
        self.start_button = self.named_button("Sıkıştırmaya başla", self.start_processing, "primary")
        self.start_button.setEnabled(False)
        self.cancel_media = self.named_button("Vazgeç", self.cancel_conversion, "ghost")
        self.cancel_media.hide()
        row.addWidget(self.cancel_media)
        row.addWidget(self.start_button)
        row.addWidget(self.open_button)
        self.grip = QSizeGrip(card)
        bind(self.grip, "Pencereyi yeniden boyutlandır", "setToolTip")
        row.addWidget(self.grip, 0, Qt.AlignmentFlag.AlignBottom)
        bottom.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        bottom.addWidget(self.progress)
        layout.addWidget(card)

    def build_utility_line(self, layout):
        from datetime import date

        row = QHBoxLayout()
        row.setSpacing(9)
        row.addWidget(label(f"©{date.today().year} {APP_NAME}", "legal"))
        divider, _ = box("legalRule", padding=0)
        row.addWidget(divider)
        row.addWidget(label("Geliştiren", "legal"))
        row.addWidget(label("Murat Yalçın", "credit"))
        divider, _ = box("legalRule", padding=0)
        row.addWidget(divider)
        self.legal_link = QLabel()
        self.legal_link.setProperty("role", "legalLink")
        self.legal_link.setOpenExternalLinks(True)
        self.legal_link.setAccessibleName("www.muratyalcin.com.tr")
        row.addWidget(self.legal_link)
        row.addStretch()
        row.addWidget(label("Opaklık", "small"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(25, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.setFixedWidth(100)
        self.opacity_slider.setMinimumHeight(21)
        bind(self.opacity_slider, "Pencere opaklığı", "setAccessibleName")
        bind(self.opacity_slider, "Pencere opaklığı %25–%100. Esc tam opaklığa döner.", "setToolTip")
        self.opacity_caption = label("100%", "small")
        self.opacity_caption.setFixedWidth(39)
        self.opacity_slider.valueChanged.connect(self.change_opacity)
        self.opacity_shortcut = QShortcut(QKeySequence("Escape"), self)
        self.opacity_shortcut.activated.connect(lambda: self.opacity_slider.setValue(100))
        row.addWidget(self.opacity_slider)
        row.addWidget(self.opacity_caption)
        layout.addLayout(row)

    def change_opacity(self, value):
        self.setWindowOpacity(value / 100)
        bind(self.opacity_caption, f"{value}%")

    def audio_changed(self):
        video = self.audio_format.currentText() in VIDEO_OUTPUTS
        bind(self.media_hint, "Görüntü ve varsa ses birlikte dönüştürülür." if video else
             "İlk ses kanalı kullanılır. Kaynak dosya korunur.")
        lossy = self.audio_format.currentText() in ("MP3", "M4A")
        self.quality_label.setVisible(lossy)
        self.bitrate.setVisible(lossy)
        self.schedule()

    def switch_tool(self, index):
        if self.exporting or self.tool == index:
            return
        self.dismiss_toast()
        self.schedule_timer.stop()
        self.cancel.set()
        self.generation += 1
        # Each tab owns its prepared files. Invalidate queued callbacks, not completed jobs.
        fields = ("entries", "results", "valid", "details", "states", "checked", "done_overwriting", "saved_to",
                  "work_dir", "finished", "analysed", "reduction", "last_input")
        self.reduction = self.slider.value()
        self.queues[self.tool] = {name: getattr(self, name) for name in fields}
        self.options_scroll.verticalScrollBar().setValue(0)
        self.tool = index
        self.tabs.button(index).setChecked(True)
        self.restore_output()
        state = self.queues.pop(index,
            dict(entries={}, results={}, valid={}, details={}, states={}, checked=set(), done_overwriting=set(), saved_to=set(),
                 work_dir=None, finished=False, analysed=False, reduction=-1, last_input=Path.home()))
        for name, value in state.items():
            setattr(self, name, value)
        media = index == MEDIA
        self.audio_panel.setVisible(media)
        self.edit_panel.setVisible(index == EDIT)
        self.document_panel.setVisible(index in (COMPRESS, DOCUMENTS))
        self.table.setColumnHidden(4, index != COMPRESS)
        self.hero_art.photo = index == DOCUMENTS
        self.hero_art.audio = media or index == EDIT
        self.hero_art.update()
        for widget, caption in zip((self.headline, self.subtitle, self.file_note), TOOLS[index][2:]):
            bind(widget, caption)
        self.rebuild_rows()
        self.configure_operation(self.reduction)
        if not self.analysed or self.sources_changed(self.valid.keys() - self.done_overwriting):
            self.schedule()
            return
        for key in self.entries:
            self.update_row(key)
        self.progress.setRange(0, 1)
        self.progress.setValue(int(self.finished))
        if self.finished:
            saved = sum(state in ("Kaydedildi", "Üzerine yazıldı") for state in self.states.values())
            if index == EDIT and saved:
                saved = 1
            bind(self.status, message("İşlem bitti · {saved} dosya kaydedildi", saved=saved)
                 if saved else ("Hazır" if self.results else "Hazırlanamadı"))
        else:
            bind(self.status, "Analiz edildi")
        self.show_details()
        self.refresh_actions()

    def format_changed(self):
        self.slider.setEnabled(self.format_box.currentText() not in OFFICE)
        self.limit_button.setEnabled(self.slider.isEnabled())
        if not self.slider.isEnabled():
            self.slider.setValue(-1)
        self.schedule()

    def configure_operation(self, reduction):
        conversion = self.tool != COMPRESS
        self.format_label.setVisible(conversion)
        self.format_box.setVisible(conversion)
        self.copy_mode.setChecked(True)
        self.set_overwrite(False)
        with QSignalBlocker(self.slider):
            self.slider.setMinimum(-1 if conversion else 0)
            self.slider.setValue(reduction)
        if conversion:
            self.raster_box.hide()
        self.slider_minimum.setVisible(not conversion)
        self.limit_button.setVisible(conversion)
        allow_reduction = self.tool != DOCUMENTS or self.format_box.currentText() not in OFFICE
        self.slider.setEnabled(allow_reduction)
        self.limit_button.setEnabled(allow_reduction)
        self.update_reduction_label(self.slider.value())
        bind(self.start_button, "MP4 oluştur" if self.tool == EDIT else
             "Dönüştür" if conversion else "Sıkıştırmaya başla")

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
        self.legal_link.setText(
            f'<a style="color:{self.colors["strong"]};" href="https://www.muratyalcin.com.tr">www.muratyalcin.com.tr</a>'
        )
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
            self.neon.set_active(self.neon_enabled and not self.isMinimized())

    def set_max_icon(self):
        self.max_button.setIcon(glyph("restore" if self.isMaximized() else "max", self.colors["muted"]))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "toast"):
            self.place_toast()
        if hasattr(self, "neon"):
            self.neon.setGeometry(self.rect())

    def set_neon(self, enabled):
        self.neon_enabled = enabled
        self.preferences.setValue("appearance/neon", enabled)
        self.neon.setGeometry(self.shell.rect())
        self.neon.raise_()
        self.neon.set_active(enabled and not self.isMinimized())

    def place_toast(self):
        # Align just below the information button without covering the title-bar controls.
        anchor = self.info_button.mapTo(self.shell, self.info_button.rect().bottomLeft())
        x = anchor.x()
        if not self.isRightToLeft():
            x += self.info_button.width() - self.toast.width()
        self.toast.move(max(10, min(x, self.shell.width() - self.toast.width() - 10)), anchor.y() + 10)

    def show_toast(self, title, body):
        bind(self.toast_title, title)
        bind(self.toast_body, body)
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
        languages = QHBoxLayout()
        languages.addWidget(label("Dil", "brand"))
        language_picker = ThemedCombo()
        language_picker.addItem(tr("Sistem dili"), "system")
        for code, name in LANGUAGES.items():
            language_picker.addItem(name, code)
        language_picker.setCurrentIndex(max(0, language_picker.findData(
            self.preferences.value("appearance/language", "system")
        )))
        languages.addWidget(language_picker, 1)
        dialog.content.addLayout(languages)
        def select_language():
            self.change_language(language_picker.currentData())
            language_picker.setItemText(0, tr("Sistem dili"))
        language_picker.currentIndexChanged.connect(select_language)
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
        neon = QCheckBox()
        bind(neon, "Hareketli neon çerçeve")
        neon.setChecked(self.neon_enabled)
        neon.toggled.connect(self.set_neon)
        dialog.content.addWidget(neon)
        dialog.content.addWidget(label("Bildirimler", "section"))
        sound = QCheckBox()
        bind(sound, "Kaydetme tamamlandığında ding-dong çal")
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

    def install_qt_translation(self):
        application = QApplication.instance()
        application.removeTranslator(self.translation)
        if self.translation.load(f"qtbase_{self.language}", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            application.installTranslator(self.translation)

    def change_language(self, preference):
        self.preferences.setValue("appearance/language", preference)
        self.language = default_language(preference)
        set_language(self.language)
        self.install_qt_translation()
        self.setLayoutDirection(direction_for(self.language))
        self.table.setHorizontalHeaderLabels([tr(x) for x in ("", "Dosya", "Özgün", "Çıktı", "Kazanç", "Durum")])
        self.table.horizontalHeaderItem(0).setToolTip(tr("Kaydedilecek dosyaları işaretleyin."))
        retranslate(self)
        self.update_destination()
        for key in self.rows:
            self.table.item(self.rows[key], 0).setToolTip(tr("Bu dosyayı kaydet"))
            self.update_row(key)
        self.show_details()
        if self.toast.isVisible():
            self.toast.adjustSize()
            self.place_toast()

    def sound_icon(self):
        self.sound_button.setIcon(glyph("sound" if self.sound else "muted", self.colors["muted"]))
        caption = "Bildirim sesi açık" if self.sound else "Bildirim sesi kapalı"
        bind(self.sound_button, caption, "setToolTip")
        bind(self.sound_button, caption, "setAccessibleName")

    def toggle_sound(self):
        self.set_sound(not self.sound)

    def show_about(self):
        dialog = self.dialog("Hakkında", 486)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(QSize(58, 58), self.devicePixelRatioF()))
        identity = QHBoxLayout()
        identity.setSpacing(14)
        identity.addWidget(logo)
        product = QVBoxLayout()
        product.setSpacing(4)
        identity.addLayout(product, 1)
        product.addWidget(label(APP_NAME, "section"))
        version = self.updater.version if self.updater else VERSION
        product.addWidget(label(message("Sürüm {version} · Masaüstü uygulaması", version=version), "muted"))
        dialog.content.addLayout(identity)
        dialog.content.addSpacing(2)
        if self.updater:
            self.updater.attach(dialog)
        dialog.content.addWidget(label(COPYRIGHT, "legal"))
        dialog.content.addWidget(label("Tüm hakları saklıdır.", "small"))
        footer = QHBoxLayout()
        footer.setSpacing(14)
        for caption, url in (("Web sitesini aç", "https://www.muratyalcin.com.tr"),
                             ("GitHub", f"https://github.com/{REPO}")):
            link = button(caption, lambda checked=False, target=url: QDesktopServices.openUrl(QUrl(target)), "ghost")
            link.setAutoDefault(False)
            link.setToolTip(url)
            link.setIcon(glyph("external", self.colors["strong"]))
            link.setIconSize(QSize(15, 15))
            link.setStyleSheet(f"color:{self.colors['strong']}; padding:6px 3px")
            footer.addWidget(link)
        footer.addStretch()
        close = button("Kapat", dialog.accept)
        close.setMinimumWidth(85)
        close.setDefault(True)
        footer.addWidget(close)
        dialog.content.addLayout(footer)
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

    def extensions(self):
        if self.tool == EDIT:
            return VIDEO
        if self.tool == MEDIA:
            return DEMUXERS
        return EXTENSIONS | (set(DEMUXERS) if self.tool == COMPRESS else HEIF_EXTENSIONS)

    def pick_files(self):
        patterns = " ".join(pattern for ext in sorted(self.extensions())
                            for pattern in (f"*{ext}", f"*{ext.upper()}"))
        picked = choose_paths(self, "Dosya ekle", self.last_input, QFileDialog.FileMode.ExistingFiles,
                              [f"{tr(TOOLS[self.tool][0])} ({patterns})", f"{tr('Tüm dosyalar')} (*)"])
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
                    if source.suffix.lower() not in self.extensions() or source.is_symlink():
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
                if self.tool == EDIT:
                    self.cuts.pop(key, None)
                self.checked.discard(key)
            self.rebuild_rows()
            self.schedule()

    def clear(self):
        if not self.exporting and self.entries:
            self.entries.clear()
            if self.tool == EDIT:
                self.cuts.clear()
            self.checked.clear()
            self.rebuild_rows()
            self.schedule()

    def rebuild_rows(self):
        media = any(e.source.suffix.lower() in DEMUXERS for e in self.entries.values())
        self.replace_mode.setVisible(self.tool == COMPRESS and not media)
        self.default_target = "1 MB sınırı"
        if self.tool == COMPRESS:
            if media:
                mixed = any(e.source.suffix.lower() not in DEMUXERS for e in self.entries.values())
                self.default_target = ("1 MB", "·", "Otomatik") if mixed else "Otomatik"
            bind(self.slider_minimum, self.default_target)
            self.update_reduction_label(self.slider.value())
            self.raster_box.setVisible(not self.entries or any(
                e.source.suffix.lower() == ".pdf" for e in self.entries.values()))
        if media and self.overwrite_mode:
            self.copy_mode.setChecked(True)
            self.set_overwrite(False)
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
        bind(self.file_count, message("{count} dosya", count=len(self.entries)))

    def check_changed(self, item):
        if item.column() != 0:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if item.checkState() == Qt.CheckState.Checked:
            self.checked.add(key)
        else:
            self.checked.discard(key)
        if self.tool == EDIT and self.finished:
            self.schedule()
        self.refresh_actions()

    def slider_changed(self, value):
        self.update_reduction_label(value)
        self.schedule()

    def update_reduction_label(self, value):
        if value < 0:
            caption = "Küçültme yok"
        elif value == 0:
            caption = self.default_target
        else:
            caption = f"%{value}"
        bind(self.percent, caption)

    def schedule(self, _state=None):
        self.schedule_timer.stop()
        self.cancel.set()
        if self.work_dir is not None:
            self.pool.submit(shutil.rmtree, self.work_dir, ignore_errors=True)
            self.work_dir = None
        self.generation += 1
        self.results.clear()
        self.valid.clear()
        self.analysed = False
        self.details.clear()
        self.states.clear()
        self.done_overwriting.clear()
        self.saved_to.clear()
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
        self.refresh_actions()
        if self.entries:
            bind(self.status, "Dosyalar eklenme sırasıyla analiz ediliyor…")
            self.schedule_timer.start()
        else:
            bind(self.status, "Dosya ekleyerek başlayın.")

    def start_preview(self):
        self.cancel = Event()
        inspect = inspect_compression if self.tool == COMPRESS else inspect_file
        if self.tool == MEDIA:
            inspect = inspect_video if self.audio_format.currentText() in VIDEO_OUTPUTS else inspect_audio
        if self.tool == EDIT:
            inspect = inspect_clip
        self.pool.submit(self.analysis_worker, self.generation, self.cancel, list(self.entries.items()), inspect)

    def analysis_worker(self, generation, cancel, entries, inspect):
        for key, entry in entries:
            if cancel.is_set():
                return
            try:
                stamp = inspect(entry.source)
                self.post(generation, self.show_analysis, key, stamp, "")
            except Exception as exc:
                self.post(generation, self.show_analysis, key, None, str(exc))
        self.post(generation, self.finish_analysis)

    def show_analysis(self, key, stamp, error):
        if stamp:
            self.valid[key] = stamp
            self.states[key] = "Analiz edildi"
            self.details[key] = "Dosya başlığı ve boyutu kontrol edildi. Çıktı işlemden sonra ölçülür."
        else:
            self.states[key] = "Analiz başarısız"
            self.details[key] = error
        self.update_row(key)
        self.show_details()

    def finish_analysis(self):
        self.analysed = True
        if self.tool == EDIT and self.entries and not self.selected_keys():
            self.table.selectRow(0)
        self.show_details()
        if self.resume_generation == self.generation:
            self.resume_generation = None
            self.start_processing()
            if self.exporting:
                return
        bind(self.status, ("Analiz edildi", f"· {len(self.valid)}/{len(self.entries)}"))
        self.refresh_actions()

    def sources_changed(self, keys):
        try:
            return any(fingerprint(self.entries[k].source) != self.valid[k] for k in keys)
        except OSError:
            return True

    def start_processing(self):
        keys = [key for key in self.entries
                if key in self.valid and key in self.checked and key not in self.done_overwriting]
        if self.tool == EDIT and not self.checked.issubset(self.valid):
            return
        if not self.analysed or self.exporting or not keys:
            return
        if not self.overwrite_mode and not self.require_output():
            return
        # A different tab may have replaced an input since analysis. Refresh copies
        # automatically, but never silently overwrite a changed original.
        if self.sources_changed(keys):
            self.schedule()
            if not self.overwrite_mode:
                self.resume_generation = self.generation
            return
        if self.finished and all(key in self.results for key in keys) and self.save_keys():
            # Retry failed copies or export to a newly selected folder without re-encoding.
            self.save()
            return
        self.dismiss_toast()
        if self.work_dir is not None:
            self.pool.submit(shutil.rmtree, self.work_dir, ignore_errors=True)
        self.generation += 1
        self.work_dir = Path(self.temp.name) / TOOL_IDS[self.tool] / str(self.generation)
        self.cancel = Event()
        self.results.clear()
        self.saved_to.clear()
        self.finished = False
        self.exporting = True
        converting = self.tool != COMPRESS
        output_format = self.format_box.currentText() if converting else None
        if self.tool == MEDIA:
            output_format = self.audio_format.currentText()
        bind(self.status, "Dosyalar dönüştürülüyor…" if converting else "Dosyalar sıkıştırılıyor…")
        self.progress.setRange(0, len(keys))
        self.progress.setValue(0)
        for widget in self.controls:
            widget.setEnabled(False)
        self.table.setEnabled(False)
        self.refresh_actions()
        self.show_details()
        if self.tool == MEDIA or any(self.entries[k].source.suffix.lower() in DEMUXERS for k in keys):
            self.start_button.hide()
            self.cancel_media.show()
            self.progress.setRange(0, 0)
        if self.tool == EDIT:
            clips = [(self.entries[k].source, self.entries[k].relative, self.valid[k], self.cuts.get(k))
                     for k in keys]
            self.pool.submit(self.edit_worker, self.generation, self.cancel, self.work_dir, keys, clips,
                             self.edit_gain.value(), RATES[self.edit_quality.value()])
            return
        self.pool.submit(
            self.preview_worker, self.generation, self.cancel, self.work_dir,
            [(key, self.entries[key], self.valid[key]) for key in keys],
            self.slider.value(), self.raster_box.isChecked(),
            output_format,
            self.bitrate.currentData(),
        )

    def edit_worker(self, generation, cancel, directory, keys, clips, gain, bitrate):
        for key in keys:
            self.post(generation, self.show_working, key)
        try:
            directory.mkdir(parents=True)
            result = edit_video(clips, directory, cancel.is_set, gain=gain, bitrate=bitrate)
            self.post(generation, self.show_result, keys[0], result, "", 1)
        except Cancelled:
            return
        except Exception as exc:
            for key in keys:
                self.post(generation, self.show_result, key, None, str(exc) or "Dosya işlenemedi.", 1)
        self.post(generation, self.finish_preview, 1)

    def post(self, generation, callback, *args):
        self.events.put((generation, callback, args))

    def preview_worker(self, generation, cancel, directory, entries, reduction, raster, output_format, kbps):
        for index, (key, entry, stamp) in enumerate(entries, 1):
            if cancel.is_set():
                return
            self.post(generation, self.show_working, key)
            scratch = directory / str(index)
            result, error = None, ""
            try:
                scratch.mkdir(parents=True)
                if fingerprint(entry.source) != stamp:
                    raise JobError("Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.")
                if output_format in VIDEO_OUTPUTS:
                    result = convert_video(entry.source, entry.relative, scratch, output_format, cancel.is_set)
                elif output_format in OUTPUTS:
                    result = convert_audio(entry.source, entry.relative, scratch, output_format, kbps, cancel.is_set)
                elif output_format:
                    result = convert(entry.source, entry.relative, scratch, output_format, cancel.is_set,
                                     reduction=None if reduction < 0 else reduction)
                elif entry.source.suffix.lower() in DEMUXERS:
                    result = compress_media(entry.source, entry.relative, scratch, reduction, cancel.is_set)
                else:
                    result = prepare(entry.source, scratch, reduction, raster, cancel.is_set)
            except Cancelled:
                return
            except Exception as exc:
                error = str(exc) or "Dosya işlenemedi."
            self.post(generation, self.show_result, key, result, error, index)
        self.post(generation, self.finish_preview, len(entries))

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
        self.states[key] = "İşleniyor…"
        if self.tool == MEDIA:
            bind(self.status, ("İşleniyor…", self.entries[key].source.name[:24]))
        self.update_row(key)

    def show_result(self, key, result, error, index):
        if not self.cancel_media.isVisible():
            self.progress.setValue(index)
        if result:
            self.results[key] = result
            if isinstance(result, Converted):
                self.states[key] = "Hazır" if result.meets_target else "Hedefin üzerinde"
                self.details[key] = message("{count} çıktı · {format} · {size}",
                                            count=len(result.files), format=result.method, size=readable_size(result.size))
            else:
                self.states[key] = "Hazır" if result.size <= result.target else "Hedefin üzerinde"
                self.details[key] = (result.method, f"· {readable_size(result.size)} / {readable_size(result.target)}")
        else:
            self.states[key] = "Hazırlanamadı"
            self.details[key] = error
        self.update_row(key)
        self.show_details()

    def cancel_conversion(self):
        if not self.cancel_media.isVisible():
            return
        self.cancel.set()
        self.restore_controls()
        self.schedule()

    def restore_controls(self):
        self.cancel_media.hide()
        self.start_button.show()
        self.exporting = False
        self.table.setEnabled(True)
        for widget in self.controls:
            widget.setEnabled(True)
        if self.tool == DOCUMENTS and self.format_box.currentText() in OFFICE:
            self.slider.setEnabled(False)
            self.limit_button.setEnabled(False)

    def finish_preview(self, count):
        self.restore_controls()
        self.progress.setRange(0, count)
        self.progress.setValue(count)
        self.finished = True
        if self.results:
            self.save()
            return
        title = ("Hazırlanamadı", f"· 0/{count}")
        bind(self.status, title)
        self.show_toast(title, next((self.details[k] for k in self.entries
                                     if self.states.get(k) == "Hazırlanamadı"), "Dosya işlenemedi."))
        self.show_details()
        self.refresh_actions()

    def update_row(self, key):
        row = self.rows[key]
        entry = self.entries[key]
        result = self.results.get(key)
        state = self.states.get(key, "Bekliyor")
        ready_color = self.colors["success"]
        if state == "Hedefin üzerinde":
            ready_color = self.colors["warning"]
        if state in ("Hazırlanamadı", "Kaydedilemedi", "Analiz başarısız"):
            ready_color = self.colors["danger"]
        if state in ("Bekliyor", "İşleniyor…", "Kaynak zaten uygun", "Analiz edildi"):
            ready_color = self.colors["muted"]
        original = self.table.item(row, 2)
        original.setText(readable_size(result.original_size if result else entry.size))
        name = self.table.item(row, 1)
        suffix = entry.source.suffix.lower()
        icon = "wave" if suffix in DEMUXERS else "pdf" if suffix == ".pdf" else "image"
        name.setIcon(glyph(icon, self.colors["strong"]))
        estimate, saving, status = (self.table.item(row, i) for i in (3, 4, 5))
        if result:
            estimate.setText(readable_size(result.size))
        elif self.tool == COMPRESS and key in self.valid:
            target = media_target if entry.source.suffix.lower() in DEMUXERS else target_size
            estimate.setText(f"≈ {readable_size(target(entry.size, self.slider.value()))}")
        else:
            estimate.setText("—")
        estimate.setForeground(QColor(self.colors["strong" if result else "muted"]))
        gain = max(0, (1 - result.size / result.original_size) * 100) if result else 0
        reduced = isinstance(result, Result) or (isinstance(result, Converted) and self.slider.value() >= 0)
        saving.setText(f"%{gain:.1f}".replace(".", ",") if reduced else "—")
        status.setText(tr(state))
        status.setToolTip(render(self.details.get(key, state)))
        status.setForeground(QColor(ready_color))

    def move_clip(self, delta):
        keys = self.selected_keys()
        if self.exporting or self.tool != EDIT or len(keys) != 1:
            return
        ordered = list(self.entries)
        row = ordered.index(keys[0])
        target = row + delta
        if 0 <= target < len(ordered):
            ordered.insert(target, ordered.pop(row))
            self.entries = {k: self.entries[k] for k in ordered}
            self.rebuild_rows()
            self.table.selectRow(target)
            self.schedule()

    def edit_clip(self):
        from .player import show_player

        keys = self.selected_keys()
        if self.exporting or self.tool != EDIT or len(keys) != 1 or keys[0] not in self.valid:
            return
        key = keys[0]
        ranges = show_player(self, self.entries[key].source, editing=True, ranges=self.cuts.get(key),
                             gain_control=self.edit_gain)
        if ranges is not None:
            self.cuts[key] = ranges
            self.schedule()

    def show_details(self):
        keys = self.selected_keys()
        key = keys[0] if len(keys) == 1 else None
        if self.tool == EDIT:
            row = self.rows.get(key, -1)
            self.edit_clip_button.setEnabled(not self.exporting and key in self.valid)
            self.move_up.setEnabled(not self.exporting and row > 0)
            self.move_down.setEnabled(not self.exporting and 0 <= row < len(self.entries) - 1)
            ranges = self.cuts.get(key, [])
            bind(self.edit_summary, "  ·  ".join(f"{a/1000:g}–{b/1000:g} s" for a, b in ranges)
                 or "MP4 · H.264 · AAC")
        self.preview_button.setEnabled(not self.exporting and key is not None and (
            key in self.valid or self.can_preview_source(key)))
        detail = self.details.get(key, "İşaretli dosyalar kaydedilir." if self.entries else "")
        bind(self.detail, detail)
        bind(self.detail, detail, "setToolTip")

    def can_preview_source(self, key):
        return (self.states.get(key) == "Format dönüştürme" or
                self.details.get(key) in ("Bu dosyada ses kanalı bulunamadı.", "Bu dosyada video bulunamadı."))

    def preview(self):
        keys = self.selected_keys()
        if self.exporting or len(keys) != 1:
            return
        key = keys[0]
        if key not in self.valid and not self.can_preview_source(key):
            return
        source = self.entries[key].source
        result = self.results.get(key)
        if self.tool == EDIT and key in self.checked and self.results:
            result = next(iter(self.results.values()))
        try:
            if source.suffix.lower() in DEMUXERS:
                from .player import show_player
                show_player(self, source, result.prepared if result else None)
            elif result and result.method in ("DOCX", "XLSX"):
                from .office import preview_office
                preview_office(self, result.prepared)
            elif result:
                show_preview(self, result)
            else:
                show_original(self, source)
        except (OSError, RuntimeError, ValueError, JobError) as exc:
            self.show_toast("Önizleme açılamadı", str(exc))

    def set_overwrite(self, enabled):
        self.overwrite_mode = enabled
        bind(self.save_hint,
            "İşaretli dosyalar kendi konumlarında değiştirilir." if enabled else
            "Yeni kopyalar seçilen çıktı klasörüne kaydedilir."
        )
        self.pick_output_button.setVisible(not enabled)
        self.open_button.setVisible(not enabled)
        self.update_destination()
        self.refresh_actions()

    def update_destination(self):
        if self.overwrite_mode:
            shown, full = tr("Kaydetme konumu · özgün dosyalar"), ""
        else:
            full = str(self.output) if self.output else tr("Çıktı klasörü seçilmedi")
            shown = full if len(full) < 77 else f"…{full[-75:]}"
        self.destination.setText(shown)
        self.destination.setToolTip(full)
        self.open_button.setEnabled(self.output is not None and not self.exporting)

    def output_group(self):
        return "files/" + TOOL_IDS[self.tool]

    def restore_output(self):
        if self.output_access:
            self.output_access.close()
        self.output_access = self.output = None
        self.output_missing = False
        group = self.output_group()
        # Migrate the former shared folder once per workspace.
        if not self.preferences.contains(group + "/outputPath"):
            group = "files"
        saved_path = self.preferences.value(group + "/outputPath", "")
        if saved_path:
            try:
                if self.use_bookmarks:
                    from .macos_bookmarks import FolderAccess

                    bookmark = self.preferences.value(group + "/outputBookmark", QByteArray())
                    self.output_access = FolderAccess(bytes(bookmark))
                    folder = self.output_access.path
                else:
                    folder = Path(saved_path)
                if not usable_folder(folder):
                    raise OSError()
                self.output = folder
                self.remember_output(self.output_access.bookmark if self.output_access else None)
            except OSError:
                self.clear_output()
        self.update_destination()

    def remember_output(self, bookmark=None, *, selected=False):
        groups = [self.output_group()]
        if selected:
            groups.append("files")
        for group in groups:
            self.preferences.setValue(group + "/outputPath", str(self.output))
            if bookmark is not None:
                self.preferences.setValue(group + "/outputBookmark", QByteArray(bookmark))
            else:
                self.preferences.remove(group + "/outputBookmark")
        self.preferences.sync()

    def clear_output(self):
        if self.output_access:
            self.output_access.close()
            self.output_access = None
        self.output = None
        self.output_missing = True
        self.update_destination()

    def pick_output(self):
        picked = choose_paths(self, "Çıktı klasörü", self.output or self.last_input, QFileDialog.FileMode.Directory)
        if picked:
            folder = Path(picked[0])
            try:
                if not usable_folder(folder):
                    raise OSError("Çıktı klasörüne erişilemiyor.")
                bookmark = None
                if self.use_bookmarks:
                    from .macos_bookmarks import create_bookmark

                    bookmark = create_bookmark(folder)
            except OSError as exc:
                self.show_toast("Çıktı klasörü açılamadı", tr(str(exc)))
                return
            if self.output_access:
                self.output_access.close()
                self.output_access = None
            self.output = folder
            self.output_missing = False
            self.remember_output(bookmark, selected=True)
            self.update_destination()
            self.refresh_actions()

    def require_output(self):
        if usable_folder(self.output):
            return True
        if self.output is not None:
            self.clear_output()
        if self.output_missing:
            dialog = self.dialog("Çıktı klasörüne erişilemiyor.", 450)
            note = label("Son seçilen çıktı klasörü kullanılamıyor. Kaydetmek için yeni bir klasör seçin.", "muted")
            note.setWordWrap(True)
            dialog.content.addWidget(note)
            dialog.actions(button("Vazgeç", dialog.reject), button("Çıktı klasörü seç", dialog.accept, "primary"))
            accepted = dialog.exec() == QDialog.DialogCode.Accepted
            dialog.deleteLater()
            if not accepted:
                return False
        self.pick_output()
        return self.output is not None

    def reveal(self):
        if self.require_output():
            try:
                open_path(self.output)
            except OSError as exc:
                self.show_toast("Çıktı klasörü açılamadı", str(exc))

    def save_keys(self):
        return [key for key in self.results if key in self.checked and key not in self.done_overwriting
                and (self.overwrite_mode or (key, self.output) not in self.saved_to)]

    def refresh_actions(self):
        self.open_button.setEnabled(self.output is not None and not self.exporting)
        keys = self.checked.intersection(self.valid).difference(self.done_overwriting)
        complete = self.tool != EDIT or self.checked.issubset(self.valid)
        self.start_button.setEnabled(self.analysed and not self.exporting and bool(keys) and complete)

    def confirm_overwrite(self, count):
        dialog = self.dialog("Dosyaların üzerine yaz", 480)
        dialog.content.addWidget(label(message("{count} dosya değiştirilecek", count=count), "section"))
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
                bind(self.status, "Hazır")
                self.show_details()
                self.refresh_actions()
                return
        elif not self.require_output():
            self.refresh_actions()
            bind(self.status, "Çıktı klasörüne erişilemiyor.")
            self.show_toast("Kaydedilemedi", "Çıktı klasörü seç")
            return
        else:
            keys = self.save_keys()
            if not keys:
                return
        self.exporting = True
        for widget in self.controls:
            widget.setEnabled(False)
        self.table.setEnabled(False)
        self.refresh_actions()
        self.show_details()
        bind(self.status, "Dosyalar kaydediliyor…")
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
                    if not usable_folder(output):
                        raise JobError("Çıktı klasörüne erişilemiyor.")
                    destination = result.save(output) if isinstance(result, Converted) else export(result, output, entry.relative)
                    state = "Kaydedildi"
                    saved += 1
                detail = str(destination)
            except (JobError, OSError) as exc:
                state, detail = "Kaydedilemedi", str(exc)
                failed += 1
            self.post(generation, self.show_saved, key, index, state, detail, in_place)
        self.post(generation, self.finish_export, saved, failed, unchanged)

    def show_saved(self, key, index, state, detail, in_place):
        if self.tool == EDIT:
            for other in self.checked - {key}:
                self.states[other] = state
                self.details[other] = detail
                self.update_row(other)
        self.states[key] = state
        self.details[key] = detail
        if not in_place and state == "Kaydedildi":
            self.saved_to.add((key, self.output))
        if in_place and state != "Kaydedilemedi":
            self.done_overwriting.add(key)
        self.progress.setValue(index)
        self.update_row(key)
        self.show_details()

    def finish_export(self, saved, failed, unchanged):
        self.restore_controls()
        self.refresh_actions()
        self.show_details()
        title = message("İşlem bitti · {saved} dosya kaydedildi", saved=saved)
        if failed and not saved:
            title = "Kaydedilemedi"
        detail = []
        if saved and not self.overwrite_mode:
            detail.append(str(self.output))
        not_prepared = sum(self.states.get(k) == "Hazırlanamadı" for k in self.checked)
        if not_prepared:
            detail.extend(("Hazırlanamadı", str(not_prepared)))
        if failed:
            detail.append(message("{failed} dosya kaydedilemedi.", failed=failed))
        if unchanged:
            detail.append(message("{unchanged} dosya zaten sınır içindeydi.", unchanged=unchanged))
        bind(self.status, title)
        self.show_toast(title, tuple(detail))
        if failed and not self.overwrite_mode and not usable_folder(self.output):
            self.require_output()
        if self.sound and saved:
            self.pool.submit(self.play_sound, self.generation)

    def play_sound(self, generation):
        if not completion_sound(Path(self.temp.name) / "ding-dong.wav"):
            self.post(generation, QApplication.beep)

    def closeEvent(self, event):
        if self.updater and self.updater.installing:
            self.show_toast("İşlem sürüyor", "İşlem tamamlandığında pencereyi kapatabilirsiniz.")
            event.ignore()
        elif self.exporting:
            self.show_toast("İşlem sürüyor", "İşlem tamamlandığında pencereyi kapatabilirsiniz.")
            event.ignore()
        elif not self.closing:
            self.closing = True
            self.schedule_timer.stop()
            self.cancel.set()
            self.cleanup = self.pool.submit(self.temp.cleanup)
            self.hide()
            event.ignore()
        else:
            if self.output_access:
                self.output_access.close()
                self.output_access = None
            event.accept()


def main():
    app = QApplication([])
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    window = App()
    if "--media" in sys.argv:
        window.switch_tool(MEDIA)
    window.show()
    if sys.platform in ("darwin", "win32") and getattr(sys, "frozen", False):
        from .update_ui import configure
        configure(window)
    return app.exec()
