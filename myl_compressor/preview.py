from __future__ import annotations

from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy

from .widgets import button, label
from .i18n import bind
from .images import HEIF_EXTENSIONS
from .conversion import read_heif


def show_preview(parent, result):
    show_document(parent, result.source, result.prepared, result.method, "Çıktı önizlemesi")


def show_original(parent, source):
    kind = source.suffix[1:].upper()
    if source.suffix.lower() in HEIF_EXTENSIONS:
        with TemporaryDirectory() as folder, closing(read_heif(source, Path(folder), lambda: None)) as frames:
            image = Path(folder) / "preview.png"
            next(frames).save(image)
            show_document(parent, source, image, kind, "Özgün")
    else:
        show_document(parent, source, source, kind, "Özgün")


def show_document(parent, source, path, method, caption):
    dialog = parent.dialog(caption, 780)
    dialog.setMinimumWidth(710)
    title = label(source.name, "section")
    title.setWordWrap(True)
    dialog.content.addWidget(title)
    image = label("", "muted")
    image.setMinimumHeight(380)
    image.setAlignment(Qt.AlignmentFlag.AlignCenter)
    image.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    dialog.content.addWidget(image, 1)
    row = QHBoxLayout()
    page_text = label("", "small")
    row.addWidget(page_text, 1)
    index = 0

    def move(offset):
        nonlocal index
        index += offset
        draw()

    back = button("Önceki", lambda: move(-1))
    advance = button("Sonraki", lambda: move(1))
    row.addWidget(back)
    row.addWidget(advance)
    row.addWidget(button("Kapat", dialog.accept, "primary"))
    dialog.content.addLayout(row)

    pdf = path.suffix.lower() == ".pdf"
    with (pdfium.PdfDocument(path) if pdf else Image.open(path)) as document:
        pages = len(document) if pdf else getattr(document, "n_frames", 1)

        def draw():
            try:
                if pdf:
                    with closing(document[index]) as page:
                        width, height = page.get_size()
                        scale = min(2.0, 1450 / max(width, height))
                        with closing(page.render(scale=scale)) as bitmap:
                            frame = bitmap.to_pil().convert("RGBA")
                else:
                    document.seek(index)
                    frame = document.convert("RGBA")
                frame.thumbnail((1280, 900), Image.Resampling.LANCZOS)
                view = QImage(frame.tobytes(), frame.width, frame.height, frame.width * 4,
                              QImage.Format.Format_RGBA8888).copy()
                pixmap = QPixmap.fromImage(view).scaled(
                    QSize(690, 430), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                image.setPixmap(pixmap)
            except (OSError, ValueError, pdfium.PdfiumError):
                bind(image, "Bu sayfanın önizlemesi oluşturulamadı.")
            back.setEnabled(index > 0)
            advance.setEnabled(index + 1 < pages)
            bind(page_text, (f"{index + 1} / {pages} ·", method))

        back.setVisible(pages > 1)
        advance.setVisible(pages > 1)
        draw()
        dialog.exec()
    dialog.deleteLater()
