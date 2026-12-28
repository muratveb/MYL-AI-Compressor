"""Exercise the Qt desktop workflow with synthetic documents."""
import random
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from pillow_heif import from_pillow
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QComboBox, QDialog, QPushButton

from myl_compressor import app, theme


def until(predicate, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        QApplication.processEvents()
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError("GUI action timed out")


def choose_confirmation(caption):
    dialog = QApplication.activeModalWidget()
    assert isinstance(dialog, QDialog)
    control = next(btn for btn in dialog.findChildren(QPushButton) if btn.text() == caption)
    control.click()


def main():
    qt = QApplication([])
    qt.setStyle("Fusion")
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory).resolve()
        source = folder / "Giriş"
        nested = source / "Çalışma"
        nested.mkdir(parents=True)
        path = nested / "Tarama.png"
        Image.frombytes("RGB", (800, 600), random.Random(32).randbytes(800 * 600 * 3)).save(path)
        small_path = source / "small.jpg"
        Image.new("RGB", (120, 80), "#abc").save(small_path)
        preferences = QSettings(str(folder / "preferences.ini"), QSettings.Format.IniFormat)
        preferences.setValue("appearance/language", "tr")
        ui = app.App(preferences)
        sounds = []
        app.completion_sound = lambda path: sounds.append(path) or True
        ui.show()
        try:
            assert ui.windowFlags() & Qt.WindowType.FramelessWindowHint
            ui.opacity_slider.setValue(0)
            assert (ui.opacity_slider.value(), ui.opacity_slider.maximum()) == (25, 100)
            assert ui.opacity_caption.text() == "25%"
            ui.opacity_slider.setValue(100)
            assert len(theme.THEMES) == 10
            for mode in ("light", "dark"):
                ui.set_appearance(mode)
                for item in theme.THEMES:
                    ui.set_theme(item.key)
                    assert ui.colors["strong"] == getattr(item, mode)
            assert preferences.value("appearance/mode") == "dark"
            assert ui.tool == app.COMPRESS
            pdf = folder / "Test.pdf"
            Image.new("RGB", (120, 80), "#abc").save(pdf)
            ui.add_paths([pdf, small_path])
            until(lambda: ui.analysed)
            assert len(ui.valid) == 2
            ui.table.selectRow(0)
            assert ui.preview_button.isEnabled()
            QTimer.singleShot(100, lambda: QApplication.activeModalWidget().accept())
            ui.preview_button.click()
            ui.clear()
            assert not ui.entries
            ui.add_paths([source])
            until(lambda: ui.analysed)
            assert not ui.results and not ui.finished
            ui.set_sound(False)
            assert not any(b.text() == "Çıktıları kaydet" for b in ui.findChildren(QPushButton))
            with patch.object(app, "choose_paths", return_value=[]):
                ui.start_button.click()
            assert not ui.exporting and not ui.results
            initial = folder / "İlk çıktı"
            initial.mkdir()
            with patch.object(app, "choose_paths", return_value=[str(initial)]):
                ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            assert len(ui.results) == 2, ui.details
            first = next(result for result in ui.results.values() if result.source.samefile(path))
            assert first.size < 1_000_000
            ui.set_neon(True)
            angle = ui.neon.angle
            until(lambda: ui.neon.angle != angle)
            ui.set_neon(False)
            assert not ui.neon.timer.isActive()

            ui.opacity_slider.setValue(85)

            def test_language_picker():
                dialog = QApplication.activeModalWidget()
                assert dialog is not None
                picker = dialog.findChild(QComboBox)
                picker.setCurrentIndex(picker.findData("fr"))
                assert dialog.windowTitle() == "Paramètres"
                assert ui.start_button.text() == "Démarrer la compression"
                assert "2" in ui.toast_title.text()
                assert str(initial) in ui.toast_body.text()
                assert len(ui.results) == 2
                assert ui.opacity_caption.text() == "85%"
                picker.setCurrentIndex(picker.findData("tr"))
                assert dialog.windowTitle() == "Ayarlar"
                dialog.reject()

            QTimer.singleShot(50, test_language_picker)
            ui.show_settings()
            assert (initial / source.name / nested.name / "Tarama_myl.png").is_file()
            destination = folder / "Çıktılar"
            destination.mkdir()
            with patch.object(app, "choose_paths", return_value=[str(destination)]):
                ui.pick_output_button.click()
            assert ui.output == destination
            with patch.object(app, "open_path") as reveal:
                ui.open_button.click()
                reveal.assert_called_once_with(destination)
            ui.slider.setValue(82)
            until(lambda: ui.analysed)
            assert not ui.results
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            key, result = next((key, result) for key, result in ui.results.items() if result.source.samefile(path))
            assert result.size < first.size and result.size <= result.target
            assert not sounds
            output = ui.output / source.name / nested.name / "Tarama_myl.png"
            assert output.stat().st_size == result.size
            assert "2 dosya kaydedildi" in ui.status.text()
            start_original = path.read_bytes()
            small_bytes = small_path.read_bytes()
            small_key = next(entry_key for entry_key in ui.entries if entry_key != key)
            check = ui.table.item(ui.rows[small_key], 0)
            check.setCheckState(Qt.CheckState.Unchecked)
            ui.replace_mode.click()
            assert ui.overwrite_mode and not ui.pick_output_button.isVisible()
            QTimer.singleShot(50, lambda: choose_confirmation("Vazgeç"))
            ui.start_button.click()
            assert path.read_bytes() == start_original
            ui.toggle_sound()
            QTimer.singleShot(50, lambda: choose_confirmation("Üzerine yaz"))
            ui.start_button.click()
            until(lambda: not ui.exporting and bool(sounds))
            assert "1 dosya kaydedildi" in ui.status.text()
            assert path.read_bytes() == output.read_bytes()
            assert small_path.read_bytes() == small_bytes
            assert key in ui.done_overwriting
            assert not ui.start_button.isEnabled()
            ui.set_sound(False)
            ui.tabs.button(app.DOCUMENTS).click()
            heic = folder / "Fotoğraf.HEIC"
            from_pillow(Image.new("RGB", (64, 48), "#1088ba")).save(heic)
            ui.add_paths([heic])
            until(lambda: ui.analysed)
            assert ui.format_box.isVisible()
            assert ui.percent.text() == "Küçültme yok" and ui.slider.isEnabled()
            ui.limit_button.click()
            assert ui.percent.text() == "1 MB sınırı"
            ui.slider.setValue(-1)
            until(lambda: ui.analysed)
            assert ui.start_button.isEnabled()
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            result = next(iter(ui.results.values()))
            assert result.method == "JPG"
            assert (destination / "Fotoğraf_converted_myl.jpg").is_file()
            assert ui.open_button.isEnabled()
            from tests.test_audio import make_video
            clip = folder / "Kayıt.mp4"
            make_video(clip)
            ui.tabs.button(app.MEDIA).click()
            ui.change_language("fr")
            assert ui.tabs.button(app.MEDIA).text() == "Vidéo et audio"
            assert ui.quality_label.text() == "Débit"
            ui.change_language("tr")
            assert not ui.entries and not ui.slider.isVisible() and not ui.overwrite_mode
            ui.audio_format.setCurrentText("WAV")
            assert not ui.bitrate.isVisible()
            ui.audio_format.setCurrentText("MP3")
            ui.add_paths([clip])
            until(lambda: ui.analysed)
            ui.start_button.click()
            ui.cancel_media.click()
            until(lambda: ui.analysed)
            assert not ui.results and not ui.exporting
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            assert next(iter(ui.results.values())).method == "MP3"
            ui.tabs.button(app.COMPRESS).click()
            assert len(ui.valid) == 2 and not ui.format_box.isVisible()
            ui.tabs.button(app.DOCUMENTS).click()
            assert next(iter(ui.results.values())) == result and ui.slider.value() == -1
            ui.tabs.button(app.MEDIA).click()
            assert ui.open_button.isEnabled()
            assert (destination / "Kayıt_myl.mp3").is_file()
            assert len(list(destination.glob("Kayıt*.mp3"))) == 1
            assert ui.headline.text() == "Ses ve video dönüştür"
            assert ui.start_button.text() == "Dönüştür"
            assert ui.open_button.text() == "Çıktı klasörünü aç"
            ui.audio_format.setCurrentText("MKV")
            assert not ui.bitrate.isVisible()
            until(lambda: ui.analysed)
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            assert next(iter(ui.results.values())).method == "MKV"
            assert (destination / "Kayıt_myl.mkv").is_file()
            assert str(destination) in ui.toast_body.text()
            assert ui.toast.y() < 90
            assert ui.toast.geometry().right() == ui.info_button.mapTo(ui.shell, ui.info_button.rect().bottomRight()).x()
            with patch.object(app.Converted, "save", side_effect=PermissionError("read only")):
                ui.start_button.click()
                until(lambda: ui.finished and not ui.exporting)
                assert ui.toast_title.text() == "Kaydedilemedi"
                assert ui.start_button.isEnabled()
            ui.start_button.click()
            until(lambda: not ui.exporting)
            assert (destination / "Kayıt_myl_2.mkv").is_file()
            ui.tabs.button(app.DOCUMENTS).click()
            ui.clear()
            ui.add_paths([pdf])
            for kind in ("Word (.docx)", "Excel (.xlsx)"):
                ui.format_box.setCurrentText(kind)
                until(lambda: ui.analysed)
                ui.start_button.click()
                until(lambda: ui.finished and not ui.exporting)
                assert not ui.slider.isEnabled()
                assert (destination / ("Test_converted_myl" + app.OFFICE[kind])).exists(), ui.details
                ui.table.selectRow(0)
                QTimer.singleShot(100, lambda: QApplication.activeModalWidget().accept())
                ui.preview_button.click()
            ui.tabs.button(app.COMPRESS).click()
            ui.clear()
            ui.slider.setValue(0)
            ui.add_paths([clip])
            until(lambda: ui.analysed)
            assert not ui.replace_mode.isVisible() and ui.percent.text() == "Otomatik"
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            assert (destination / "Kayıt_myl.mp4").stat().st_size < clip.stat().st_size
            ui.tabs.button(app.DOCUMENTS).click()
            documents = folder / "Documents"
            documents.mkdir()
            with patch.object(app, "choose_paths", return_value=[str(documents)]):
                ui.pick_output()
            ui.format_box.setCurrentText("JPEG")
            until(lambda: ui.analysed)
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            converted = documents / "Test_converted_myl.jpg"
            assert converted.exists()
            ui.tabs.button(app.COMPRESS).click()
            assert ui.output == destination
            ui.clear()
            ui.add_paths([converted])
            until(lambda: ui.analysed)
            converted.chmod(0o600)
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            assert (destination / "Test_converted_myl_myl.jpg").exists(), ui.details
            ui.tabs.button(app.DOCUMENTS).click()
            assert ui.output == documents and ui.results
            ui.tabs.button(app.EDIT).click()
            edits = folder / "Edited"
            edits.mkdir()
            with patch.object(app, "choose_paths", return_value=[str(edits)]):
                ui.pick_output()
            second = folder / "Second.mp4"
            make_video(second, sound=False)
            ui.add_paths([clip, second])
            until(lambda: ui.analysed)
            ui.move_down.click()
            until(lambda: ui.analysed)
            assert next(iter(ui.entries.values())).source == second
            ui.table.selectRow(1)

            deadline = time.monotonic() + 8

            def edit_range():
                modal = QApplication.activeModalWidget()
                spins = modal.findChildren(QDoubleSpinBox)
                if time.monotonic() > deadline:
                    modal.reject()
                    return
                if spins[1].maximum() < .8:
                    QTimer.singleShot(100, edit_range)
                    return
                spins[0].setValue(.2)
                spins[1].setValue(.6)
                for caption in ("Seçimi sil", "Uygula"):
                    next(b for b in modal.findChildren(QPushButton) if b.text() == caption).click()

            QTimer.singleShot(350, edit_range)
            ui.edit_clip_button.click()
            until(lambda: ui.analysed)
            assert next(iter(ui.cuts.values()))[0] == (0, 200), ui.cuts
            ui.start_button.click()
            until(lambda: ui.finished and not ui.exporting)
            assert (edits / "Second_edit_myl.mp4").exists(), ui.details
            reloaded = QSettings(str(folder / "preferences.ini"), QSettings.Format.IniFormat)
            restored = app.App(reloaded)
            try:
                for tab, folder_name in ((app.EDIT, edits), (app.DOCUMENTS, documents),
                                         (app.MEDIA, destination), (app.COMPRESS, destination)):
                    restored.switch_tool(tab)
                    assert restored.output == folder_name, (tab, restored.output)
                relocated = folder / "Yeni çıktı"
                destination.rename(relocated)
                with patch.object(app, "choose_paths", return_value=[]):
                    QTimer.singleShot(50, lambda: choose_confirmation("Çıktı klasörü seç"))
                    assert not restored.require_output()
                assert restored.output is None
                with patch.object(app, "choose_paths", return_value=[str(relocated)]):
                    QTimer.singleShot(50, lambda: choose_confirmation("Çıktı klasörü seç"))
                    assert restored.require_output()
                assert restored.output == relocated
                assert reloaded.value("files/outputPath") == str(relocated)
            finally:
                restored.close()
                until(lambda: restored.cleanup.done())
        finally:
            ui.close()
            until(lambda: ui.cleanup.done())
            QApplication.processEvents()
        print("GUI: frameless shell, 20 looks, exact export, selectable overwrite, confirmation and chime passed.")


if __name__ == "__main__":
    main()
