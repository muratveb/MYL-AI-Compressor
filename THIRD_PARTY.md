# Üçüncü taraf bileşenler

Paketler aşağıdaki projelerin bileşenlerini kendi lisansları altında dağıtır. Dağıtılan Python paketlerinin lisans bildirimleri paket metaverisine eklenir.

- [python-docx](https://python-docx.readthedocs.io/) 1.2.0, [openpyxl](https://openpyxl.readthedocs.io/) 3.1.5 ve et-xmlfile — çevrimdışı Word ve Excel çıktıları
- [PyAV](https://github.com/PyAV-Org/PyAV) 19.1.0 (BSD-3-Clause), [FFmpeg](https://ffmpeg.org/) ve [LAME](https://lame.sourceforge.io/) — yerel ses okuma ve kodlama. Dağıtımda kullanılan ikili kitaplıklar platforma göre değişir.
- [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) görüntü okuma ve yazma
- [pikepdf](https://github.com/pikepdf/pikepdf) Mozilla Public License 2.0, PDF yapısı ve [qpdf](https://github.com/qpdf/qpdf)
- [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) Apache 2.0 veya BSD-3-Clause, [PDFium](https://pdfium.googlesource.com/pdfium/) ve bileşenleri
- [Qt](https://doc.qt.io/qt-6/licensing.html), [PySide6 ve Shiboken6](https://doc.qt.io/qtforpython-6/licenses.html) — dağıtılan arayüz bileşenleri, LGPL 3.0
- [Python](https://www.python.org/psf/license/)
- [PyInstaller](https://pyinstaller.org/en/stable/license.html) paketleyici ve önyükleyici lisansları

HEIC dönüşümünde ana uygulama, giriş ve çıktı dosyalarını bağımsız bir komut satırı programıyla paylaşır. [Kod çözücünün kaynak dosyası](tools/heic_decoder.py) ve [GPL 2.0 lisansı](licenses/GPL-2.0.txt) bu depodadır. [pillow-heif 1.9.0](https://github.com/bigcat88/pillow_heif/tree/v1.9.0) ikili paketi yalnızca bu yardımcı programda bulunur. Bileşenlerin kaynak ve lisans bilgileri yardımcı programdaki pillow-heif paket metaverisine eklenir.

Qt kütüphanelerinin [kaynak dağıtımları](https://download.qt.io/official_releases/qt/) ve [Qt for Python kaynak kodu](https://code.qt.io/cgit/pyside/pyside-setup.git/) yayımlanır. Kullanılan sürüm `requirements.txt` dosyasında belirtilir. [LGPL 3.0](licenses/LGPL-3.0.txt) ve [GPL 3.0](licenses/GPL-3.0.txt) metinleri pakete dahildir. Qt bileşenlerini değiştirmek ve kendi kullanımınız için yeniden birleştirmek üzere, proje kaynak kodunu değiştirilmiş kütüphanelerle çalıştırabilir veya `package_app.py` ile tekrar paketleyebilirsiniz. Uygulamanın telif bildirimi, LGPL kapsamındaki bileşenlere ilişkin haklarınızı sınırlandırmaz.
