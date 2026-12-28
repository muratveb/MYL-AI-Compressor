"""Delay the network check until the window has been shown."""
from threading import Thread

from PySide6.QtCore import QObject, QTimer, Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices

from . import updates
from .i18n import bind
from .widgets import button, label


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
        self.version = f"{updates.VERSION} ({updates.bundle_info(app)['CFBundleVersion']})"
        self.busy = self.installing = self.checked = False
        self.available = self.installed = self.panel = None
        self.status = ""
        self.finished.connect(self.complete, Qt.ConnectionType.QueuedConnection)

    def automatic(self):
        if not self.checked and not self.window.closing:
            self.start()

    def attach(self, dialog):
        self.panel = dialog
        dialog.setMinimumWidth(420)
        self.notice = label("", "muted")
        self.notice.setWordWrap(True)
        self.action = button("", self.clicked)
        self.action.setObjectName("checkUpdates")
        dialog.content.addWidget(self.notice)
        dialog.content.addWidget(self.action)
        dialog.finished.connect(self.detach)
        self.refresh()

    def detach(self, *_):
        self.panel = None

    def refresh(self):
        if not self.panel:
            return
        bind(self.notice, self.status)
        self.notice.setVisible(bool(self.status))
        caption = "Güncellemeleri denetle"
        if self.installed:
            caption = "Klasörü aç"
        elif self.available:
            caption = "İndir ve kur"
        bind(self.action, caption)
        self.action.setEnabled(not self.busy)
        self.panel.adjustSize()

    def clicked(self):
        if self.installed:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.installed.parent)))
        elif not self.busy:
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
        self.available = None
        if result is False:
            self.status = "Güncelleme başarısız"
        elif installing:
            self.installed = result
            self.status = "Güncelleme kuruldu. Uygulamayı yeniden açın."
        elif result:
            self.available = result
            self.status = ("Yeni sürüm var", result.tag)
        else:
            self.status = "Uygulama güncel"
        self.refresh()
        if not self.panel and (installing or self.available):
            self.window.show_toast(self.status, ("Hakkında", "·", "İndir ve kur") if self.available else "GitHub")
