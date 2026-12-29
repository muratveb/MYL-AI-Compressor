"""Delay the network check until the window has been shown."""
from threading import Thread

from PySide6.QtCore import QObject, QSize, QTimer, Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices

from . import APP_NAME, updates
from .i18n import bind, tr
from PySide6.QtWidgets import QMessageBox, QBoxLayout, QHBoxLayout, QVBoxLayout

from .widgets import box, button, glyph, label


def configure(window):
    app = updates.standalone()
    if app:
        window.updater = Updater(window, app)
        QTimer.singleShot(5000, window.updater, window.updater.automatic)


class Updater(QObject):
    finished = Signal(object, bool)

    def __init__(self, window, app):
        super().__init__(window)
        self.window = window
        self.app = app
        self.version = f"{updates.VERSION} ({updates.build_number(app)})"
        self.busy = self.installing = self.checked = False
        self.available = self.installed = self.panel = None
        self.status = ""
        self.finished.connect(self.complete, Qt.ConnectionType.QueuedConnection)

    def automatic(self):
        if not self.checked and not self.window.closing:
            self.start()

    def attach(self, dialog):
        self.panel = dialog
        dialog.setMinimumWidth(486)
        c = self.window.colors
        card, layout = box("updates", padding=15, spacing=12)
        self.card_layout = layout
        card.setStyleSheet(f"""
            QFrame[role="updates"] {{background:{c['raised']}; border-radius:15px; border:1px solid {c['line']};}}
            QPushButton {{border-radius:12px; padding:8px 14px; font-weight:700;}}
            QPushButton#checkUpdates {{color:{c['strong']}; background:{c['selected']}; border:1px solid {c['selected']};}}
            QPushButton#checkUpdates:hover, QPushButton#checkUpdates:focus {{border-color:{c['strong']};}}
            QPushButton#checkUpdates:pressed {{background:{c['panel']};}}
            QPushButton#checkUpdates:disabled {{background:{c['panel']}; color:{c['muted']};}}
        """)
        status = QHBoxLayout()
        status.setSpacing(10)
        self.badge = label("")
        self.badge.setFixedSize(32, 32)
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status.addWidget(self.badge)
        details = QVBoxLayout()
        details.setSpacing(2)
        self.notice = label("", "brand")
        self.notice.setWordWrap(True)
        details.addWidget(self.notice)
        self.source = label("GitHub Releases", "legal")
        details.addWidget(self.source)
        status.addLayout(details, 1)
        layout.addLayout(status)
        self.action = button("Güncelleme denetle", self.check)
        self.action.setObjectName("checkUpdates")
        self.action.setIcon(glyph("refresh", c["strong"]))
        self.install_button = button("Programı güncelle", self.apply, "primary")
        self.install_button.setObjectName("installUpdate")
        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch()
        for item in (self.action, self.install_button):
            item.setAutoDefault(False)
            item.setIconSize(QSize(18, 18))
            actions.addWidget(item)
        layout.addLayout(actions)
        dialog.content.addWidget(card)
        dialog.finished.connect(self.detach)
        self.refresh()

    def detach(self, *_):
        self.panel = None

    def refresh(self):
        if not self.panel:
            return
        c = self.window.colors
        success = self.installed or self.status == "Uygulama güncel"
        failed = self.status == "Güncelleme başarısız"
        symbol = "refresh" if self.busy else "check" if success else "info"
        color = c["danger"] if failed else c["success"] if success else c["strong"]
        self.badge.setStyleSheet(f"background:{c['panel']}; border-radius:16px")
        self.badge.setPixmap(glyph(symbol, color).pixmap(QSize(20, 20), self.panel.devicePixelRatioF()))
        bind(self.notice, self.status or APP_NAME)
        self.source.setText("GitHub Releases" + ("  ·  " + self.available.tag if self.available else ""))
        self.action.setEnabled(not self.busy)
        self.action.setVisible(not self.installed)
        bind(self.install_button, "Klasörü aç" if self.installed else "Programı güncelle")
        self.install_button.setIcon(glyph("folder" if self.installed else "download", c["ink"]))
        self.install_button.setVisible(bool(self.installed or self.available))
        self.install_button.setEnabled(not self.busy)
        inline = not self.available and not self.installed
        self.card_layout.setDirection(QBoxLayout.Direction.LeftToRight if inline else QBoxLayout.Direction.TopToBottom)
        self.card_layout.setStretch(0, 1 if inline else 0)
        self.panel.adjustSize()

    def check(self):
        if not self.busy:
            self.start()

    def apply(self):
        if self.installed:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.installed.parent)))
        elif self.available and not self.busy:
            self.start(self.available)

    def start(self, release=None):
        self.checked = self.busy = True
        self.installing = bool(release)
        self.status = "İşleniyor…"
        self.refresh()

        def task():
            try:
                result = updates.install(self.app, release) if release else updates.latest(self.app)
            except Exception:
                result = False
            try:
                self.finished.emit(result, bool(release))
            except RuntimeError:
                pass  # A background check finished after shutdown.

        Thread(target=task, daemon=True).start()

    def complete(self, result, installing):
        self.busy = self.installing = False
        if self.window.closing:
            return
        if installing and result and self.app.suffix.lower() == ".exe":
            if self.window.exporting:
                self.status = "İşlem sürüyor"
                self.window.show_toast(self.status, "İşlem tamamlandığında pencereyi kapatabilirsiniz.")
                self.refresh()
                return
            answer = QMessageBox.question(self.panel or self.window, tr("Programı güncelle"),
                tr("Önce çalışmanızı kaydedin. Uygulama kapatılıp kurulum başlatılsın mı?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes or self.window.exporting:
                self.status = "Yeni sürüm var"
                self.refresh()
                return
            try:
                updates.launch_setup(self.app, result, self.available)
            except (OSError, ValueError):
                result = False
            else:
                if self.panel:
                    self.panel.reject()
                self.window.close()
                return
        self.available = None
        if result is False:
            self.status = "Güncelleme başarısız"
        elif installing:
            self.installed = result
            self.status = "Güncelleme kuruldu. Uygulamayı yeniden açın."
        elif result:
            self.available = result
            self.status = "Yeni sürüm var"
        else:
            self.status = "Uygulama güncel"
        self.refresh()
        if not self.panel and (installing or self.available):
            self.window.show_toast(self.status, (self.available.tag, "·", "Hakkında", "·", "Programı güncelle") if self.available else "GitHub")
