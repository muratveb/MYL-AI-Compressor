"""Exercise the Apple Silicon dialog without network access or real installs."""
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from myl_compressor.app import App
from myl_compressor.update_ui import Updater
from myl_compressor import updates


def main():
    qt = QApplication([])
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        win = App(QSettings(str(root/'prefs.ini'), QSettings.Format.IniFormat))
        with patch.object(updates, 'bundle_info', return_value={'CFBundleVersion': '21'}):
            updater = Updater(win, root)
        win.updater = updater

        def wait():
            deadline = time.monotonic()+4
            while updater.busy and time.monotonic() < deadline:
                QTest.qWait(15)
            assert not updater.busy

        release = updates.Release('v1.0.0-build.22', '', 100, 'a'*64)
        with patch.object(updates, 'latest', side_effect=[OSError(), release]) as check, \
                patch.object(updates, 'install', return_value=root/'test.app') as install:
            updater.automatic()
            updater.automatic()
            wait()
            assert check.call_count == 1 and win.toast.isHidden()
            d = win.dialog('Hakkında')
            updater.attach(d)
            d.show()
            assert updater.install_button.isHidden()
            updater.action.click()
            wait()
            assert updater.available == release and not install.called
            assert updater.action.isVisible() and updater.install_button.isVisible()
            updater.install_button.click()
            d.reject()
            wait()
            install.assert_called_once_with(root, release)
            assert updater.installed and updater.panel is None
        with patch.object(updates, 'latest', return_value=release):
            updater.installed = None
            win.dismiss_toast()
            updater.start()
            wait()
            assert not win.toast.isHidden() and updater.available == release
        win.close()
        qt.processEvents()
        print('Offline startup, manual check, install consent and notification passed')


if __name__ == "__main__":
    main()
