"""Offline interface localization. Turkish strings are stable catalog keys."""
import csv
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QLocale, Qt

LANGUAGES = {
    "tr": "Türkçe", "en": "English", "de": "Deutsch", "fr": "Français",
    "es": "Español", "it": "Italiano", "pt": "Português", "nl": "Nederlands",
    "ru": "Русский", "uk": "Українська", "pl": "Polski", "cs": "Čeština",
    "ro": "Română", "hu": "Magyar", "sv": "Svenska", "da": "Dansk", "fi": "Suomi",
    "el": "Ελληνικά", "bg": "Български", "sr": "Српски", "ar": "العربية",
    "he": "עברית", "fa": "فارسی", "hi": "हिन्दी", "id": "Bahasa Indonesia",
    "vi": "Tiếng Việt", "th": "ไทย", "zh": "简体中文", "ja": "日本語", "ko": "한국어",
}
RTL = frozenset({"ar", "fa", "he"})
LANGUAGE = "tr"

CORE = (
    ("Ayarlar", "Settings"), ("Hakkında", "About"), ("Dosya sıkıştırma", "File compression"),
    ("Dosya ekle", "Add files"), ("Klasör ekle", "Add folder"), ("Dosyalar", "Files"),
    ("Seçileni kaldır", "Remove selected"), ("Temizle", "Clear"),
    ("Dosyaları veya klasörü bırakın", "Drop files or a folder"),
    ("Dosya", "File"), ("Özgün", "Original"), ("Çıktı", "Output"),
    ("Kazanç", "Reduction"), ("Durum", "Status"), ("Önizlemeyi aç", "Open preview"),
    ("İşlem", "Operation"), ("Sıkıştırma", "Compression"), ("Format dönüştürme", "Format conversion"),
    ("Hedef küçültme", "Target reduction"), ("Otomatik", "Automatic"),
    ("Kaydetme yöntemi", "Save method"), ("Klasöre kopyala", "Copy to folder"),
    ("İlgili dosyanın üzerine yaz", "Overwrite source file"), ("Çıktı klasörü seç", "Choose output folder"),
    ("Çıktı klasörünü aç", "Open output folder"), ("Çıktıları kaydet", "Save outputs"),
    ("Sıkıştırmaya başla", "Start compression"), ("Dönüştür", "Convert"),
    ("Opaklık", "Opacity"), ("Görünüm", "Appearance"), ("Sisteme uy", "Use system setting"),
    ("Açık", "Light"), ("Koyu", "Dark"), ("Renk teması", "Color theme"),
    ("Bildirimler", "Notifications"), ("Dil", "Language"), ("Kapat", "Close"),
    ("Bekliyor", "Queued"), ("Analiz edildi", "Analyzed"), ("İşleniyor…", "Processing…"),
    ("Hazır", "Ready"), ("Hazırlanamadı", "Failed"), ("Kaydedildi", "Saved"),
    ("İşlem tamamlandı", "Processing complete"), ("Vazgeç", "Cancel"), ("Üzerine yaz", "Overwrite"),
    ("Çıktı önizlemesi", "Output preview"), ("Önceki", "Previous"), ("Sonraki", "Next"),
    ("Aç", "Open"), ("Seç", "Select"), ("Çıktı klasörü", "Output folder"),
)
ENGLISH = dict(CORE) | {
    "Zaman çizelgesi": "Timeline",
    "Güncelleme denetle": "Check for updates",
    "Programı güncelle": "Update app",
    "Yeni sürüm var": "New version available",
    "Uygulama güncel": "Up to date",
    "Güncelleme başarısız": "Update failed",
    "Güncelleme kuruldu. Uygulamayı yeniden açın.": "Update installed. Reopen the app.",
    "Klasörü aç": "Open folder",
    "Önce çalışmanızı kaydedin. Uygulama kapatılıp kurulum başlatılsın mı?": "Save your work first. Close the app and start setup?",

    "Ses kalitesi": "Audio quality", "Ses yükseltme": "Audio boost",
    "Taşımak için parçaya çift tıklayıp sürükleyin.": "Double-click a segment and drag it to move it.",
    "Buradan böl": "Split at playhead", "Parçayı sil": "Delete segment", "Geri al": "Undo",
    "Video düzenleme": "Video editing",
    "İşaretli videolar sırayla tek MP4 dosyasına kaydedilir.": "Checked videos are joined in order into one MP4.",
    "Klip düzenle": "Edit clip",
    "MP4 oluştur": "Create MP4",
    "Başlangıç": "Start",
    "Bitiş": "End",
    "Seçimi tut": "Keep selection",
    "Seçimi sil": "Delete selection",
    "Sıfırla": "Reset",
    "Uygula": "Apply",

    "Fotoğraf ve belge": "Photos and documents",
    "Dosya daha fazla küçültülemedi.": "The file could not be reduced further.",
    "Görüntü ve varsa ses birlikte dönüştürülür.": "Video and audio, if present, are converted together.",
    "Bu dosyada video bulunamadı.": "No video track was found.",
    "Oynat": "Play", "Duraklat": "Pause", "Ses": "Sound",
    "Fotoğraf": "Photos", "Video ve Ses": "Video & Audio",
    "PDF sıkıştırma": "PDF compression", "Fotoğraf araçları": "Photo tools",
    "PDF boyutunu azaltın veya sayfaları görsele dönüştürün.": "Compress a PDF or turn its pages into images.",
    "Görselleri sıkıştırın veya formatını değiştirin.": "Compress images or change their format.",
    "Ses ve video dönüştür": "Convert audio and video", "Bit hızı": "Bit rate",
    "Video ve ses formatlarını değiştirin veya videodan ses çıkarın.": "Convert video and audio files or extract a soundtrack.",
    "İlk ses kanalı kullanılır. Kaynak dosya korunur.": "Uses the first audio track. The original file is preserved.",
    "Bu dosyada ses kanalı bulunamadı.": "No audio track was found in this file.",
    "Medya dosyası okunamadı.": "Unable to read this media file.",
    "PDF ve görselleri çevrimdışı küçültün ve dönüştürün.": "Compress and convert PDF files and images offline.",
    "PDF, JPG, PNG, WebP ve diğer görseller": "PDF, JPG, PNG, WebP and other images",
    "Dosya ekleyerek başlayın.": "Add files to get started.",
    "Çıktı klasörü seçilmedi": "No output folder selected",
    "Çıktı klasörüne erişilemiyor.": "The output folder is unavailable.",
    "Çıktı klasörü izni saklanamadı.": "The output folder permission could not be saved.",
    "Son seçilen çıktı klasörü kullanılamıyor. Kaydetmek için yeni bir klasör seçin.":
        "The last output folder is unavailable. Choose a new folder to save files.",
    "Küçültme yok": "No reduction",
    "Hazırlanan çıktı değişti. Dosyayı yeniden işleyin.": "The prepared output changed. Process the file again.",
    "Gerekirse PDF’yi görsele dönüştür": "Rasterize PDF pages if needed",
    "Kaydetme tamamlandığında ding-dong çal": "Play a chime when processing completes",
    "Hareketli neon çerçeve": "Animated neon border",
    "Geliştiren": "Powered by",
    "İleri PDF sıkıştırmasında metin seçimi ve arama kaybolabilir.": "Advanced PDF compression may remove text selection and search.",
    "Sistem dili": "System language",
    "Dosyalar eklenme sırasıyla analiz ediliyor…": "Analyzing files in the order added…",
    "Analiz tamamlandı · {ready}/{total} dosya hazır.": "Analysis complete · {ready}/{total} files ready.",
    "Dosyalar dönüştürülüyor…": "Converting files…",
    "Dosyalar sıkıştırılıyor…": "Compressing files…",
    "Hazırlanan çıktıları önizleyebilir veya kaydedebilirsiniz.": "Preview or save the prepared outputs.",
    "İşaretli dosyalar kaydedilir.": "Checked files will be saved.",
    "Yeni kopyalar seçilen çıktı klasörüne kaydedilir.": "New copies are saved to the selected output folder.",
    "İşaretli dosyalar kendi konumlarında değiştirilir.": "Checked files will be replaced in their original locations.",
    "İşaretli dosyaların sıkıştırılmış sürümleri özgün dosyaların yerine geçecek. Bu işlem uygulamadan geri alınamaz.":
        "Compressed versions will replace checked source files. This cannot be undone in the app.",
    "Dosyaların üzerine yaz": "Overwrite files", "{count} dosya değiştirilecek": "{count} files will be replaced",
    "Bu dosyayı kaydet": "Save this file", "Kaydedilecek dosyaları işaretleyin.": "Check the files to save.",
    "Çıktı formatı": "Output format", "Hedef küçültme yüzdesi": "Target reduction percentage",
    "Bildirim sesi": "Notification sound", "Bildirim sesi açık": "Notification sound on",
    "Bildirim sesi kapalı": "Notification sound off", "Bildirimi kapat": "Dismiss notification",
    "Simge durumuna küçült": "Minimize", "Ekranı kapla / geri yükle": "Maximize / restore",
    "Pencereyi yeniden boyutlandır": "Resize window", "Pencere opaklığı": "Window opacity",
    "Pencere opaklığı %25–%100. Esc tam opaklığa döner.": "Window opacity 25–100%. Esc restores full opacity.",
    "HEIC için Format dönüştürme işlemini seçin.": "Choose Format conversion for HEIC.",
    "HEIC görseli açılamadı.": "The HEIC image could not be opened.",
    "Telif Hakları Murat Yalçın'a aittir.": "Copyright belongs to Murat Yalçın.",
    "Tüm hakları saklıdır.": "All rights reserved.", "Web sitesini aç": "Open website",
    "Sürüm {version} · Masaüstü uygulaması": "Version {version} · Desktop app",
    "{count} dosya": "{count} files", "1 MB sınırı": "1 MB limit", "Analiz başarısız": "Analysis failed",
    "Dosya başlığı ve boyutu kontrol edildi. Çıktı işlemden sonra ölçülür.":
        "File header and size checked. Output is measured after processing.",
    "{count} çıktı · {format} · {size}": "{count} outputs · {format} · {size}",
    "Hedefin üzerinde": "Above target", "Kaydedilemedi": "Save failed",
    "Kaynak zaten uygun": "Source already fits", "Üzerine yazıldı": "Replaced",
    "Kaydetme konumu · özgün dosyalar": "Save location · source files",
    "Dosyalar kaydediliyor…": "Saving files…",
    "İşlem bitti · {saved} dosya kaydedildi": "Complete · {saved} files saved",
    "{failed} dosya kaydedilemedi.": "{failed} files could not be saved.",
    "{unchanged} dosya zaten sınır içindeydi.": "{unchanged} files were already under the limit.",
    "Tüm çıktılar 1 MB sınırının altında.": "All outputs are under 1 MB each.",
    "Önizleme açılamadı": "Could not open preview",
    "Bu sayfanın önizlemesi oluşturulamadı.": "Could not preview this page.",
    "İşlem sürüyor": "Processing", "İşlem tamamlandığında pencereyi kapatabilirsiniz.": "Close the window after processing.",
    "Konum:": "Location:", "Klasör:": "Folder:", "Dosya adı:": "File name:",
    "Dosya türü:": "File type:", "Tüm dosyalar": "All files", "PDF ve görseller": "PDF and images",
    "Yeni dosya eklenmedi": "No new files added",
    "Desteklenen dosyaları seçin veya zaten listede olup olmadığını kontrol edin.":
        "Choose supported files or check whether they are already listed.",
    "Çıktı klasörü açılamadı": "Could not open output folder",
    "Gelişmiş PDF sıkıştırması metin seçimini ve aramayı kaldırabilir.": "Advanced PDF compression may remove text selection and search.",
    "Özgün kopya": "Original copy", "Kayıpsız PDF": "Lossless PDF",
    "PDF görselleri · metin korunur": "PDF images · text preserved",
    "Görsel sıkıştırma": "Image compression", "Görsel küçültme": "Image resizing",
    "Kayıpsız": "Lossless", "Kayıpsız TIFF": "Lossless TIFF", "TIFF küçültme": "TIFF resizing",
    "İleri PDF": "Advanced PDF",
    "Desteklenmeyen dosya türü.": "Unsupported file type.",
    "1 MB altına güvenli bir çıktı hazırlanamadı.": "A safe output under 1 MB could not be prepared.",
    "Kaynak dosya değişti. Dosyayı listeye yeniden ekleyin.": "The source file changed. Add it to the list again.",
    "PDF parola korumalı.": "The PDF is password-protected.",
    "Hazırlanan çıktı 1 MB sınırı kontrolünü geçemedi.": "The prepared output did not pass the 1 MB limit check.",
    "Dosya salt okunur.": "The file is read-only.",
    "Çıktı yolu seçilen klasörün dışında.": "The output path is outside the selected folder.",
    "Bu dosya için kullanılabilir çıktı adı bulunamadı.": "No available output filename was found.",
    "PDF sayfa içermiyor.": "The PDF has no pages.",
    "Parola korumalı PDF'nin güvenlik ayarları korunuyor.": "The password-protected PDF’s security settings are preserved.",
    "Dijital imzalı PDF'nin imzasını korumak için özgün dosya gerekiyor.": "The original is required to retain the PDF’s digital signature.",
    "Form, ek veya açıklama içeren PDF'nin etkileşimli öğeleri korunuyor.": "The PDF’s forms, attachments and annotations are preserved.",
    "PDF 1 MB altına inmedi. Sayfaları görsele dönüştürme seçeneği kapalı.": "The PDF did not fit under 1 MB. Rasterization is disabled.",
    "PDF, okunabilirlik için belirlenen en düşük çözünürlükte 1 MB altına inmedi.": "The PDF did not fit under 1 MB at the minimum readable resolution.",
    "Dosya içeriği uzantısıyla eşleşmiyor.": "The file contents do not match its extension.",
    "Bu çok kareli görsel, kareleri korunarak 1 MB altına indirilemedi.": "The image could not fit under 1 MB while preserving all frames.",
    "Dosya işlenemedi.": "The file could not be processed.",
    "PDF sayfaları işlenemedi.": "The PDF pages could not be processed.",
}

EXTRA = (
    "Hareketli neon çerçeve", "Sistem dili", "Tüm hakları saklıdır.", "Geliştiren",
    "Hazırlanan çıktıları önizleyebilir veya kaydedebilirsiniz.",
    "İşlem bitti · {saved} dosya kaydedildi", "Tüm çıktılar 1 MB sınırının altında.",
    "Fotoğraf", "Video ve Ses", "PDF sıkıştırma", "Fotoğraf araçları",
    "PDF boyutunu azaltın veya sayfaları görsele dönüştürün.", "Görselleri sıkıştırın veya formatını değiştirin.",
    "Ses ve video dönüştür", "Bit hızı", "Video ve ses formatlarını değiştirin veya videodan ses çıkarın.",
    "İlk ses kanalı kullanılır. Kaynak dosya korunur.", "Bu dosyada ses kanalı bulunamadı.",
    "Medya dosyası okunamadı.", "Oynat", "Duraklat", "Ses", "Çıktı formatı", "Önizleme açılamadı",
    "Görüntü ve varsa ses birlikte dönüştürülür.", "Bu dosyada video bulunamadı.",
    "Fotoğraf ve belge", "Dosya daha fazla küçültülemedi.",
    "Video düzenleme", "İşaretli videolar sırayla tek MP4 dosyasına kaydedilir.", "Klip düzenle", "MP4 oluştur", "Başlangıç", "Bitiş", "Seçimi tut", "Seçimi sil", "Sıfırla", "Uygula",
    "Buradan böl", "Parçayı sil", "Geri al",
    "Ses kalitesi", "Ses yükseltme", "Taşımak için parçaya çift tıklayıp sürükleyin.",
    "Zaman çizelgesi",
    "Güncelleme denetle",
    "Programı güncelle",
    "Yeni sürüm var",
    "Uygulama güncel",
    "Güncelleme başarısız",
    "Güncelleme kuruldu. Uygulamayı yeniden açın.",
    "Klasörü aç",
    "Önce çalışmanızı kaydedin. Uygulama kapatılıp kurulum başlatılsın mı?",
)

def load_catalogs():
    path = Path(__file__).with_name("locales.tsv")
    with path.open(encoding="utf-8", newline="") as stream:
        catalogs = {}
        for code, *text in csv.reader(stream, delimiter="\t"):
            keys = tuple(key for key, _ in CORE) + EXTRA
            if len(text) != len(keys):
                raise ValueError(f"{code}: invalid catalog length {len(text)}")
            catalogs[code] = dict(zip(keys, text, strict=True))
        return catalogs


CATALOGS = load_catalogs()


def default_language(preferences="system", locale=None):
    if preferences in LANGUAGES:
        return preferences
    current = locale or QLocale.system()
    for name in (*current.uiLanguages(), current.name()):
        code = name.replace("_", "-").split("-")[0].lower()
        if code in LANGUAGES:
            return code
    return "en"


def set_language(code):
    global LANGUAGE
    LANGUAGE = code


def direction_for(code):
    return Qt.LayoutDirection.RightToLeft if code in RTL else Qt.LayoutDirection.LeftToRight


def tr(text):
    if LANGUAGE == "tr":
        return text
    catalog = CATALOGS.get(LANGUAGE, {})
    if text in catalog or text in ENGLISH:
        return catalog.get(text, ENGLISH.get(text, text))
    if text.startswith("İleri PDF · "):
        return f"{tr('İleri PDF')} · {text.removeprefix('İleri PDF · ')}"
    for prefix in ("Dosya işlenemedi.", "PDF sayfaları işlenemedi."):
        if text.startswith(prefix + " "):
            return tr(prefix) + text[len(prefix):]
    return text


@dataclass(frozen=True)
class Message:
    key: str
    values: dict


def message(key, **values):
    return Message(key, values)


def render(source):
    if isinstance(source, Message):
        return tr(source.key).format(**{key: render(value) if isinstance(value, Message) else value
                                      for key, value in source.values.items()})
    if isinstance(source, tuple):
        return " ".join(render(value) for value in source)
    return tr(source)


def bind(widget, source, setter="setText"):
    bindings = getattr(widget, "_localized", None)
    if bindings is None:
        bindings = widget._localized = {}
    bindings[setter] = source
    getattr(widget, setter)(render(source))


def retranslate(root):
    from PySide6.QtWidgets import QWidget

    for widget in (root, *root.findChildren(QWidget)):
        for setter, source in getattr(widget, "_localized", {}).items():
            getattr(widget, setter)(render(source))
