from __future__ import annotations

import os
import queue
import shutil
import tempfile
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from tkinter import filedialog, messagebox, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD

from . import APP_NAME, COPYRIGHT, VERSION, theme
from .desktop import completion_sound, open_path, system_dark
from .engine import EXTENSIONS, Cancelled, JobError, Result, export, prepare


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


class App:
    def __init__(self, root, can_drop):
        self.root = root
        root.title(APP_NAME)
        root.geometry("1100x750")
        root.minsize(850, 645)
        self.dark = system_dark()
        self.sound = True
        self.temp = tempfile.TemporaryDirectory(prefix="myl-compressor-")
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="myl")
        self.events = queue.Queue()
        self.entries: dict[str, Entry] = {}
        self.results: dict[str, Result] = {}
        self.details: dict[str, str] = {}
        self.output = None
        self.generation = 0
        self.cancel = Event()
        self.pending = None
        self.work_dir = None
        self.exporting = False
        self.finished = False
        self.closing = False
        self.toast = None
        self.progress_active = False
        self.settings = tk.DoubleVar(value=0)
        self.raster = tk.BooleanVar(value=True)
        self.percent = tk.StringVar(value="%0 · Otomatik")
        self.summary = tk.StringVar(value="0 dosya")
        self.destination = tk.StringVar(value="Çıktı klasörü seçilmedi")
        self.status = tk.StringVar(value="Dosya veya klasör ekleyerek başlayın.")
        self.detail = tk.StringVar(value="")
        self.controls = []
        self.build(can_drop)
        self.set_theme()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(45, self.poll)

    def card(self, parent, padding):
        return ttk.Frame(parent, style="Card.TFrame", padding=padding)

    def button(self, parent, caption, command, style="TButton"):
        button = ttk.Button(parent, text=caption, command=command, style=style)
        button.pack(side="left", padx=(0, 7))
        self.controls.append(button)
        return button

    def build(self, can_drop):
        shell = ttk.Frame(self.root, padding=(20, 15))
        shell.pack(fill="both", expand=True)
        self.hero = tk.Canvas(shell, height=106, highlightthickness=0, bd=0)
        self.hero.pack(fill="x")
        tools = ttk.Frame(self.hero, style="Hero.TFrame")
        self.theme_button = ttk.Button(tools, command=self.toggle_theme, style="Hero.TButton")
        self.theme_button.pack(side="left", padx=(0, 7))
        self.sound_button = ttk.Button(tools, text="🔔  Ses açık", command=self.toggle_sound,
                                       style="Hero.TButton")
        self.sound_button.pack(side="left", padx=(0, 7))
        ttk.Button(tools, text="Hakkında", command=self.about, style="Hero.TButton").pack(side="left")
        self.hero_window = self.hero.create_window(0, 0, anchor="ne", window=tools)
        self.hero.bind("<Configure>", lambda _event: self.draw_banner())

        toolbar = self.card(shell, (14, 9))
        toolbar.pack(fill="x", pady=(11, 0))
        self.button(toolbar, "＋  Dosya ekle", self.pick_files, "Accent.TButton")
        self.button(toolbar, "Klasör ekle", self.pick_folder)
        self.button(toolbar, "Seçileni çıkar", self.remove)
        self.button(toolbar, "Listeyi temizle", self.clear)
        if can_drop:
            ttk.Label(toolbar, text="Dosya ve klasörleri buraya bırakın",
                      style="Muted.Card.TLabel").pack(side="right")

        settings = self.card(shell, (14, 8))
        settings.pack(fill="x", pady=9)
        settings.columnconfigure(0, weight=1)
        ttk.Label(settings, text="Hedef küçültme", style="Heading.Card.TLabel").grid(row=0, sticky="w")
        ttk.Label(settings, textvariable=self.percent, style="Accent.Card.TLabel").grid(row=0, column=1, sticky="e")
        slider = ttk.Scale(settings, from_=0, to=95, variable=self.settings, command=self.slider_changed)
        slider.grid(row=1, columnspan=2, sticky="ew", pady=4)
        slider.bind("<Left>", lambda _event: self.inc_slider(-1))
        slider.bind("<Right>", lambda _event: self.inc_slider(1))
        self.controls.append(slider)
        ttk.Label(settings, text="Otomatik · 1 MB altı", style="Muted.Card.TLabel").grid(row=2, sticky="w")
        ttk.Label(settings, text="%95", style="Muted.Card.TLabel").grid(row=2, column=1, sticky="e")
        raster = ttk.Checkbutton(settings, text="Gerekirse PDF sayfalarını görsele dönüştür",
                                 variable=self.raster, command=self.schedule)
        raster.grid(row=3, columnspan=2, sticky="w", pady=(5, 0))
        self.controls.append(raster)

        files = self.card(shell, (14, 9))
        files.pack(fill="both", expand=True)
        heading = self.card(files, 0)
        heading.pack(fill="x", pady=(0, 6))
        ttk.Label(heading, text="Dosyalar", style="Heading.Card.TLabel").pack(side="left")
        ttk.Label(heading, textvariable=self.summary, style="Muted.Card.TLabel").pack(side="right")
        table = self.card(files, 0)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=("original", "estimate", "saving", "method"), height=5)
        for column, caption, width, minimum, anchor in (
            ("#0", "Dosya", 290, 150, "w"), ("original", "Özgün", 102, 80, "e"),
            ("estimate", "Tahmini çıktı", 111, 94, "e"), ("saving", "Küçülme", 84, 64, "e"),
            ("method", "Durum / yöntem", 228, 145, "w"),
        ):
            self.tree.heading(column, text=caption, anchor=anchor)
            self.tree.column(column, width=width, minwidth=minimum, anchor=anchor,
                             stretch=column in ("#0", "method"))
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.selected)
        self.tree.bind("<Double-1>", self.preview)
        self.tree.bind("<Delete>", lambda _event: self.remove())
        self.empty = ttk.Label(self.tree, text="Dosya listeniz boş", style="Empty.TLabel")
        self.empty.place(relx=.5, rely=.54, anchor="center")

        detail = self.card(files, 0)
        detail.pack(fill="x", pady=(6, 0))
        self.preview_button = ttk.Button(detail, text="Önizlemeyi aç", command=self.preview)
        self.preview_button.pack(side="right", padx=(7, 0))
        self.preview_button.state(["disabled"])
        detail_text = ttk.Label(detail, textvariable=self.detail, style="Muted.Card.TLabel")
        detail_text.pack(side="left", fill="x", expand=True)
        detail.bind("<Configure>", lambda event: detail_text.configure(wraplength=max(300, event.width - 160)))

        footer = self.card(shell, (14, 8))
        footer.pack(fill="x", pady=(9, 0))
        self.button(footer, "Çıktı klasörü…", self.pick_output)
        self.open_button = ttk.Button(footer, text="Klasörü aç", command=self.reveal)
        self.open_button.pack(side="left", padx=(0, 8))
        self.open_button.state(["disabled"])
        self.save_button = ttk.Button(footer, text="Çıktıları kaydet", command=self.save, style="Accent.TButton")
        self.save_button.pack(side="right")
        self.save_button.state(["disabled"])
        ttk.Label(footer, textvariable=self.destination, style="Muted.Card.TLabel").pack(side="left")

        strip = ttk.Frame(shell)
        strip.pack(fill="x", pady=(6, 0))
        self.progress = ttk.Progressbar(strip, mode="determinate", length=124)
        self.progress.pack(side="right", padx=(8, 0), pady=3)
        ttk.Label(strip, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        if can_drop:
            for widget in (self.hero, toolbar, self.tree, self.empty):
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self.drop)

    def set_theme(self):
        self.colors = theme.apply(self.root, self.tree, self.dark)
        self.theme_button.configure(text="☀  Açık tema" if self.dark else "☾  Koyu tema")
        self.draw_banner()

    def draw_banner(self):
        theme.draw_banner(self.hero, self.hero_window, self.colors, APP_NAME)

    def toggle_theme(self):
        self.dark = not self.dark
        self.set_theme()

    def toggle_sound(self):
        self.sound = not self.sound
        self.sound_button.configure(text="🔔  Ses açık" if self.sound else "🔕  Ses kapalı")

    def about(self):
        messagebox.showinfo(
            f"{APP_NAME} hakkında",
            f"{APP_NAME}  {VERSION}\n\nPDF ve görselleri bilgisayarınızda işler.\n"
            f"SGK boyut sınırı: 1.000.000 bayttan küçük.\n\n{COPYRIGHT}\nTüm hakları saklıdır.",
            parent=self.root,
        )

    def pick_files(self):
        patterns = tuple(pattern for ext in sorted(EXTENSIONS) for pattern in (f"*{ext}", f"*{ext.upper()}"))
        picked = filedialog.askopenfilenames(parent=self.root, title="Dosyaları seçin",
                                             filetypes=[("PDF ve görseller", patterns), ("Tüm dosyalar", "*")])
        if picked:
            self.add_paths(map(Path, picked))

    def pick_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title="Taranacak klasörü seçin")
        if folder:
            self.add_paths([Path(folder)])

    def drop(self, event):
        if not self.exporting:
            self.add_paths(map(Path, self.root.tk.splitlist(event.data)))
        return "copy"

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
                    if source.suffix.lower() not in EXTENSIONS or (is_folder and source.is_symlink()):
                        continue
                    relative = prefix / source.relative_to(root)
                    source = source.resolve(strict=True)
                    key = os.path.normcase(str(source))
                    if key in self.entries or not source.is_file():
                        continue
                    self.entries[key] = Entry(source, relative, source.stat().st_size)
                    self.tree.insert("", "end", iid=key, text=str(relative))
                except (OSError, ValueError):
                    continue
        if len(self.entries) != before:
            self.schedule()
        else:
            self.status.set("Listeye yeni bir desteklenen dosya eklenmedi.")

    def remove(self):
        selection = self.tree.selection()
        if self.exporting or not selection:
            return
        for key in selection:
            self.entries.pop(key)
            self.tree.delete(key)
        self.schedule()

    def clear(self):
        if not self.exporting and self.entries:
            self.tree.delete(*self.entries)
            self.entries.clear()
            self.schedule()

    def inc_slider(self, delta):
        if not self.exporting:
            value = min(95, max(0, round(self.settings.get()) + delta))
            self.settings.set(value)
            self.slider_changed(value)
        return "break"

    def slider_changed(self, value):
        level = round(float(value))
        self.percent.set("%0 · Otomatik" if not level else f"%{level}")
        self.schedule()

    def schedule(self):
        self.cancel.set()
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None
        if self.work_dir is not None:
            self.pool.submit(shutil.rmtree, self.work_dir, ignore_errors=True)
            self.work_dir = None
        self.generation += 1
        self.results.clear()
        self.details.clear()
        self.finished = False
        self.save_button.state(["disabled"])
        for key, entry in self.entries.items():
            self.tree.item(key, values=(readable_size(entry.size), "—", "—", "Bekliyor…"), tags=("pending",))
        self.selected()
        self.update_summary()
        self.set_progress(0, len(self.entries))
        if self.entries:
            self.empty.place_forget()
            self.status.set("Yeni hedef için tahmin hazırlanıyor…")
            self.pending = self.root.after(270, self.start_preview)
        else:
            self.empty.place(relx=.5, rely=.54, anchor="center")
            self.status.set("Dosya veya klasör ekleyerek başlayın.")

    def start_preview(self):
        self.pending = None
        self.cancel = Event()
        self.work_dir = Path(self.temp.name) / str(self.generation)
        self.pool.submit(self.preview_worker, self.generation, self.cancel, self.work_dir,
                         list(self.entries.items()), round(self.settings.get()), self.raster.get())

    def preview_worker(self, generation, cancel, directory, entries, reduction, raster):
        for index, (key, entry) in enumerate(entries, 1):
            if cancel.is_set():
                return
            self.events.put((generation, self.show_working, (key, index)))
            scratch = directory / str(index)
            result, error = None, ""
            try:
                scratch.mkdir(parents=True)
                result = prepare(entry.source, scratch, reduction, raster, cancel.is_set)
            except Cancelled:
                return
            except Exception as exc:
                error = str(exc) or "Dosya işlenemedi."
            self.events.put((generation, self.show_result, (key, index, result, error)))
        self.events.put((generation, self.finish_preview, ()))

    def poll(self):
        for _ in range(32):
            try:
                generation, callback, args = self.events.get_nowait()
            except queue.Empty:
                break
            if generation == self.generation:
                callback(*args)
        if not self.closing:
            self.root.after(45, self.poll)

    def show_working(self, key, index):
        if not self.progress_active:
            self.progress.configure(mode="indeterminate")
            self.progress.start(18)
            self.progress_active = True
        entry = self.entries[key]
        self.tree.item(key, values=(readable_size(entry.size), "Ölçülüyor…", "—", "Sıkıştırma deneniyor"),
                       tags=("pending",))
        self.status.set(f"Boyut tahmini hazırlanıyor · {index}/{len(self.entries)}")

    def show_result(self, key, index, result, error):
        entry = self.entries[key]
        if result:
            self.results[key] = result
            percent = 100 * (1 - result.size / result.original_size)
            reached = result.size <= result.target
            method = result.method if reached else "Yüzde hedefi aşıldı"
            self.tree.item(key, values=(readable_size(result.original_size), readable_size(result.size),
                                        f"%{percent:.1f}".replace(".", ","), method),
                           tags=("ready" if reached else "warning",))
            self.details[key] = (f"{result.method} · {result.size:,} bayt · "
                                 f"hedef en çok {result.target:,} bayt.").replace(",", ".")
        else:
            self.tree.item(key, values=(readable_size(entry.size), "—", "—", "Hazırlanamadı"), tags=("error",))
            self.details[key] = error
        self.update_summary()
        self.selected()

    def finish_preview(self):
        self.finished = True
        self.set_progress(len(self.entries), len(self.entries))
        self.save_button.state(["!disabled"] if self.results else ["disabled"])
        self.status.set(f"{len(self.results)}/{len(self.entries)} dosya 1 MB altında hazır.")

    def set_progress(self, value, total):
        if self.progress_active:
            self.progress.stop()
            self.progress_active = False
        self.progress.configure(mode="determinate", value=value, maximum=max(1, total))

    def update_summary(self):
        caption = f"{len(self.entries)} dosya"
        if self.results:
            total = sum(result.size for result in self.results.values())
            caption += f"  ·  Hazır çıktıların toplamı {readable_size(total)}"
        self.summary.set(caption)

    def selected(self, _event=None):
        selection = self.tree.selection()
        key = selection[0] if len(selection) == 1 else None
        self.detail.set(self.details.get(key, "Bir satır seçerek işlem ayrıntılarını görüntüleyin."))
        self.preview_button.state(["!disabled"] if key in self.results and not self.exporting else ["disabled"])

    def preview(self, _event=None):
        selection = self.tree.selection()
        if self.exporting or len(selection) != 1 or selection[0] not in self.results:
            return
        result = self.results[selection[0]]
        try:
            directory = Path(tempfile.mkdtemp(prefix="view-", dir=self.temp.name))
            copied = directory / result.source.name
            shutil.copyfile(result.prepared, copied)
            open_path(copied)
        except OSError as exc:
            messagebox.showerror(APP_NAME, str(exc), parent=self.root)

    def pick_output(self):
        selected = filedialog.askdirectory(parent=self.root, title="Çıktı klasörünü seçin",
                                           initialdir=str(self.output or Path.home()))
        if selected:
            self.output = Path(selected)
            label = str(self.output)
            self.destination.set(label if len(label) <= 40 else f"…{label[-39:]}")
            self.open_button.state(["!disabled"])

    def reveal(self):
        if self.output:
            try:
                open_path(self.output)
            except OSError as exc:
                messagebox.showerror(APP_NAME, str(exc), parent=self.root)

    def save(self):
        if self.exporting or not self.finished or not self.results:
            return
        if self.output is None:
            self.pick_output()
        if self.output is None:
            return
        self.exporting = True
        for widget in (*self.controls, self.save_button):
            widget.state(["disabled"])
        self.selected()
        ready = [(key, self.entries[key], result) for key, result in self.results.items()]
        self.status.set("Çıktılar kaydediliyor…")
        self.set_progress(0, len(ready))
        self.pool.submit(self.export_worker, self.generation, self.output, ready, len(self.entries) - len(ready))

    def export_worker(self, generation, output, ready, failed):
        saved = 0
        for index, (key, entry, result) in enumerate(ready, 1):
            try:
                destination = export(result, output, entry.relative)
                saved += 1
                error = ""
            except (OSError, JobError) as exc:
                failed += 1
                destination, error = None, str(exc)
            self.events.put((generation, self.show_saved, (key, index, len(ready), destination, error)))
        self.events.put((generation, self.finish_export, (saved, failed)))
    def show_saved(self, key, index, total, destination, error):
        values = list(self.tree.item(key, "values"))
        values[-1] = "Kaydedildi" if destination else "Kaydedilemedi"
        tags = self.tree.item(key, "tags") if destination else ("error",)
        self.tree.item(key, values=values, tags=tags)
        self.details[key] = str(destination) if destination else error
        self.selected()
        self.set_progress(index, total)

    def finish_export(self, saved, failed):
        self.exporting = False
        if self.sound:
            self.pool.submit(self.play_sound, self.generation)
        for widget in (*self.controls, self.save_button):
            widget.state(["!disabled"])
        self.selected()
        title = f"İşlem bitti · {saved} dosya kaydedildi"
        body = f"{failed} dosya kaydedilemedi. Ayrıntılar tabloda." if failed else "Çıktılar 1 MB sınırının altında."
        self.status.set(f"{title}. {body}")
        if self.toast is not None and self.toast.winfo_exists():
            self.toast.destroy()
        toast = self.toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.transient(self.root)
        toast.configure(bg=self.colors["accent"])
        frame = self.card(toast, (13, 9))
        frame.pack(fill="both", expand=True, padx=1, pady=1)
        ttk.Label(frame, text=title, style="Heading.Card.TLabel").pack(anchor="w")
        ttk.Label(frame, text=body, style="Muted.Card.TLabel").pack(anchor="w", pady=(3, 6))
        ttk.Button(frame, text="Kapat", command=toast.destroy).pack(anchor="e")
        toast.update_idletasks()
        x = self.root.winfo_rootx() + self.root.winfo_width() - toast.winfo_reqwidth() - 22
        y = self.root.winfo_rooty() + self.root.winfo_height() - toast.winfo_reqheight() - 48
        toast.geometry(f"+{max(0, x)}+{max(0, y)}")
        toast.after(6500, lambda: toast.destroy() if toast.winfo_exists() else None)

    def play_sound(self, generation):
        if not completion_sound(Path(self.temp.name) / "ding-dong.wav"):
            self.events.put((generation, self.root.bell, ()))

    def close(self):
        if self.closing:
            return
        if self.exporting:
            self.status.set("Çıktılar kaydediliyor…")
            return
        self.closing = True
        self.cancel.set()
        if self.pending is not None:
            self.root.after_cancel(self.pending)
        cleanup = self.pool.submit(self.temp.cleanup)
        self.root.withdraw()

        def wait_for_cleanup():
            if cleanup.done():
                self.pool.shutdown(wait=False)
                self.root.destroy()
            else:
                self.root.after(45, wait_for_cleanup)

        wait_for_cleanup()


def main():
    root = tk.Tk()
    try:
        TkinterDnD._require(root)
        can_drop = True
    except RuntimeError:
        can_drop = False
    App(root, can_drop)
    root.mainloop()
