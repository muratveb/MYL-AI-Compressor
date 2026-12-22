"""Exercise the desktop UI with synthetic documents and a real Tk display."""
import random
import tempfile
import time
import tkinter as tk
from pathlib import Path

from PIL import Image

from myl_compressor import app


def until(root, predicate, timeout=45):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        root.update()
        if predicate():
            return
        time.sleep(.02)
    raise AssertionError("GUI action timed out")


def main():
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory).resolve()
        source = folder / "Giriş"
        nested = source / "Çalışma"
        nested.mkdir(parents=True)
        path = nested / "Tarama.png"
        Image.frombytes("RGB", (800, 600), random.Random(32).randbytes(800 * 600 * 3)).save(path)
        Image.new("RGB", (120, 80), "#abc").save(source / "small.jpg")
        root = tk.Tk()
        root.report_callback_exception = lambda _kind, exception, _traceback: (_ for _ in ()).throw(exception)
        ui = app.App(root, False)
        sounds = []
        app.completion_sound = lambda path: sounds.append(path) or True
        try:
            root.update()
            was_dark = ui.dark
            ui.theme_button.invoke()
            assert ui.dark is not was_dark
            ui.add_paths([source])
            until(root, lambda: ui.finished)
            assert len(ui.results) == 2, ui.details
            original_result = next(result for result in ui.results.values() if result.source.samefile(path))
            assert original_result.size < 1_000_000 and len(ui.results) == 2
            ui.slider.set_value(82)
            until(root, lambda: ui.finished)
            new_result = next(result for result in ui.results.values() if result.source.samefile(path))
            assert new_result.size < original_result.size and new_result.size <= new_result.target
            ui.output = folder / "Çıktılar"
            ui.sound_button.invoke()
            assert not ui.sound
            ui.save_button.invoke()
            until(root, lambda: not ui.exporting and ui.toast is not None)
            assert not sounds
            output = ui.output / source.name / nested.name / "Tarama_myl.png"
            assert output.stat().st_size == new_result.size
            assert "2 dosya kaydedildi" in ui.status.get()
            ui.sound_button.invoke()
            ui.save_button.invoke()
            until(root, lambda: not ui.exporting and bool(sounds))
            assert (output.parent / "Tarama_myl_2.png").exists()
        finally:
            ui.close()
            root.mainloop()
        print("GUI: themes, folder import, slider, exact export, toast and sound switch passed.")


if __name__ == "__main__":
    main()
