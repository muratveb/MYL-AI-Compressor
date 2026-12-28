"""Offline Office export. Use PDF text geometry and preserve scans as pictures."""
from contextlib import closing
from io import BytesIO
import re

import pypdfium2 as pdfium

from .engine import JobError

OFFICE = {"Word (.docx)": ".docx", "Excel (.xlsx)": ".xlsx"}


def rows_from_page(page, check):
    # PDF text runs need not be stored in visual row order.
    runs = []
    with closing(page.get_textpage()) as text:
        current = []
        for i in range(text.count_chars()):
            if i % 512 == 0:
                check()
            char = text.get_text_range(i, 1)
            if not char or char in ("\n", "\r", "\t"):
                current = []
                continue
            char = re.sub(r"[\x00-\x1f\ud800-\udfff\ufffe\uffff]", "", char)
            if not char.strip():
                if current:
                    current[2] += " "
                continue
            x, y, right, top = text.get_charbox(i)
            mid = (y + top) / 2
            if not current or x - current[3] > 12 or abs(mid - current[0]) > 8:
                current = [mid, x, char, right]
                runs.append(current)
            else:
                current[2] += char
                current[3] = right
    lines = []
    for mid, x, value, _ in sorted(runs, reverse=True):
        if not lines or lines[-1][0] - mid > 5:
            lines.append((mid, []))
        lines[-1][1].append((x, value.strip()))
    return [[value for _, value in sorted(line)] for _, line in lines]


def pages(source, frames, check):
    if source.suffix.lower() != ".pdf":
        for frame in frames:
            yield [], frame
        return
    with pdfium.PdfDocument(source) as document:
        for index in range(len(document)):
            check()
            with closing(document[index]) as page:
                rows = rows_from_page(page, check)
                if rows:
                    yield rows, None
                else:
                    scale = min(2, 2400 / max(page.get_size()))
                    with closing(page.render(scale=scale)) as bitmap:
                        yield [], bitmap.to_pil().copy()


def export_office(source, frames, output, check):
    from docx import Document
    from docx.shared import Inches
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image

    word = output.suffix == ".docx"
    document = Document() if word else Workbook()
    if not word:
        document.remove(document.active)
    number = 0
    for number, (rows, image) in enumerate(pages(source, frames, check), 1):
        check()
        if word:
            if number > 1:
                document.add_page_break()
            if rows:
                document.add_paragraph("\n".join("\t".join(row) for row in rows))
        else:
            sheet = document.create_sheet(str(number))
            for r, row in enumerate(rows, 1):
                for c, value in enumerate(row, 1):
                    cell = sheet.cell(r, c, value)
                    # Untrusted PDF strings must never become spreadsheet formulas.
                    cell.data_type = "s"
                    col = sheet.column_dimensions[cell.column_letter]
                    col.width = min(75, max(col.width, len(value) + 3))
        if image is not None:
            data = BytesIO()
            image.convert("RGB").save(data, "PNG")
            data.seek(0)
            width = min(6, 8 * image.width / image.height)
            if word:
                document.add_picture(data, width=Inches(width))
            else:
                picture = Image(data)
                picture.width = width * 96
                picture.height = picture.width * image.height / image.width
                sheet.add_image(picture, "A1")
    if not number:
        raise JobError("No pages were found.")
    check()
    document.save(output)


def preview_office(parent, path):
    from zipfile import ZipFile
    from docx import Document
    from openpyxl import load_workbook
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QTextEdit
    from .widgets import button

    dialog = parent.dialog("Çıktı önizlemesi", 780)
    view = QTextEdit()
    view.setReadOnly(True)
    view.setMinimumHeight(380)
    dialog.content.addWidget(view)
    if path.suffix == ".docx":
        lines = [p.text for p in Document(path).paragraphs]
    else:
        with closing(load_workbook(path, read_only=True)) as book:
            lines = ["\t".join(str(v or "") for v in row)
                     for sheet in book for row in sheet.iter_rows(max_row=500, values_only=True)]
    view.setPlainText("\n".join(lines))
    cursor = view.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if name.startswith(("word/media/", "xl/media/")):
                cursor.insertBlock()
                cursor.insertImage(QImage.fromData(archive.read(name)).scaledToWidth(650))
    dialog.content.addWidget(button("Kapat", dialog.accept, "primary"))
    dialog.exec()
    dialog.deleteLater()
