# MYL AI Compressor

[Türkçe](#türkçe) · [English](#english) · [Canlı Tanıtım / Live Showcase](https://muratveb.github.io/MYL-AI-Compressor/) · [Sürümler / Releases](https://github.com/muratveb/MYL-AI-Compressor/releases) · [Mağaza Paketleme / Store Packaging](STORE.md)

---

## Türkçe

**MYL AI Compressor**, PDF, görsel, ses ve video dosyalarını tamamen bilgisayarınızda, çevrimdışı olarak sıkıştıran ve dönüştüren bir masaüstü uygulamasıdır. Belgeleriniz, geçici önizlemeleriniz ve çıktı dosyalarınız cihazınızda kalır; reklam, analitik, hesap kaydı veya telemetri içermez. PDF ve görsel sıkıştırma çıktıları **1.000.000 bayttan küçüktür**.

**Windows x64 · GitHub** — Build 20 kullanıcıları yeni Setup.exe dosyasını bir kez elle kurmalıdır. Ardından uygulama açıldıktan beş saniye sonra GitHub üzerinden Windows sürümlerini denetler. GitHub IP adresinizi ve uygulama sürümünü görür. Dosyalarınız gönderilmez. ⓘ → Hakkında → Güncelleme denetle → Programı güncelle ile indirilen kurucunun boyutu ve GitHub SHA-256 değeri kontrol edilir. Çalışmanızı kaydedip kapanışı onaylayın ve kurulum sihirbazını tamamlayın. Microsoft Store kurulumları kendi güncelleme sistemini kullanır.

**Apple Silicon test sürümü** — GitHub sürümü açılıştan beş saniye sonra en son kararlı sürüm bilgisini GitHub’dan ister. GitHub bağlantı sırasında IP adresini ve uygulama sürümünü görür. Dosyalarınız gönderilmez. **Hakkında → Güncelleme denetle → Programı güncelle** seçilirse paket indirilir, GitHub SHA-256 değeri ve uygulama imzasının bütünlüğü doğrulanır. Uygulamalar klasöründeki kurulumun önceki kopyası aynı klasörde gizli bir yedekte tutulur. Diğer konumlardan çalıştırıldığında yeni kopya boşsa kullanıcının `~/Applications` klasöründeki hedefe kurulur. Güncellemeyi kullanmak için uygulamayı kapatıp kurulu kopyayı açın.

Klip düzenleyicisinde %0 tüm kurguyu gösterir. %100 ile milisaniye düzeyine yakınlaşabilirsiniz. Yatay çubukla zamanı kaydırın. Zaman çizelgesinde Shift + yön tuşları 1 ms ilerler veya geri gider. Görüntü hassasiyeti videonun kare hızına bağlıdır.

### Dört çalışma sekmesi

- **Sıkıştırma** — PDF, görsel, ses ve video ekleyin. Otomatik medya hedefi %30 küçültmedir. Yüzdeyi çubuktan değiştirebilirsiniz. Ses örnekleme hızı, görüntü çözünürlüğü veya kalite düşebilir. İlk video ve ses izi korunur. Medya ayrı dosyaya kaydedilir. Daha küçük çıktı üretilemezse kaynak korunur.
- **Format dönüştürme** — Fotoğraf ve belgeleri dönüştürün. PDF metnini Word (.docx) veya sayfa başına bir çalışma sayfasıyla Excel (.xlsx) olarak aktarın. Metinsiz sayfalar görsel olarak eklenir. OCR uygulanmaz. Karmaşık yerleşim ve sütunlar değişebilir. Format dönüşümünde boyut sınırı varsayılan olarak kapalıdır.
- **Video ve Ses** — MP4, MOV, MKV, WebM, M4V, 3GP, AVI veya ses dosyaları (MP3, M4A, AAC, WAV, FLAC, OGG, Opus) ekleyin. İlk video izini varsa ilk ses iziyle birlikte MP4, MOV, MKV veya WebM olarak dönüştürün. Altyazılar ve ek izler aktarılmaz. İlk ses izini MP3, M4A (AAC), WAV veya FLAC olarak kaydedin. MP3 ve M4A için 128–320 kbps seçilebilir. Çok kanallı ses stereoya çevrilir. Destek, dosyanın içindeki kodeğe bağlıdır.
- **Video düzenleme** — Videoları ekleyin, bir satır seçin ve **Klip düzenle** düğmesini açın. Zaman çizelgesine tıklayıp jiletle bölün. Parça seçip çöp kutusuna veya Delete tuşuna basın. Kalan parçalar boşluksuz oynatılır. Geri alma için ↶ veya ⌘Z/Ctrl+Z kullanın. Sağ/sol oklar 10 ms, Shift ile 1 ms ilerler veya geri gider. Yukarı/aşağı oklar parça seçer. Oynatıcıda başlangıç ve bitişi işaretleyin veya saniye girin. **Seçimi tut** ile kırpın ya da **Seçimi sil** ile aradan bir bölüm çıkarın. Güncellenen zaman çizelgesinde birden çok bölüm silebilirsiniz. **Uygula** ile listeye dönün, oklarla sıralayın ve **MP4 oluştur** düğmesine basın. İşaretlenen klipler tek dosyaya yazılır. İlk klibin oranı korunur, uzun kenar en fazla 1920 piksel olur. Video H.264, varsa ilk ses izi AAC olarak yeniden kodlanır. Sessiz bölümlere sessizlik eklenir.

Bir parçaya çift tıklayın ve tutamaç göründüğünde parçayı istediğiniz aralığa sürükleyin. Dikey çizgi bırakma yerini gösterir. **Ses yükseltme** ile önizleme sırasında 0 ile +12 dB arasında kazanç seçin. **Uygula** ile tüm düzenlemenin ses ayarını güncelleyin. Oynatıcıdaki dinleme düzeyi çıktı sesini etkilemez. **Ses kalitesi** AAC bit hızını belirler (128–320 kbps, varsayılan 192 kbps). Yüksek bit hızı kaynaktaki kayıp ayrıntıları geri getirmez.

Her sekme kendi listesini ve son seçilen çıktı klasörünü kullanır. İlk kullanımda önceden kayıtlı klasör devralınır.

Dosyaya çift tıklayarak önizleyin. Dönüşümden sonra oynatıcının üst kısmından özgün dosya ve hazırlanan çıktı arasında geçiş yapın. Klasöre kopyalama modunda çıktılar seçili klasöre otomatik kaydedilir. Kayıtlı bir klasör yoksa işlem başlamadan önce bir klasör seçin. **Çıktı klasörünü aç** ile dosyalarınıza ulaşın. Özgün dosyanın üzerine yazmak ayrıca onay gerektirir. Sekmeler arası geçişte dosya listeleri ve sonuçlar oturum boyunca korunur. Çevrimdışı çalışır, ayrı bir FFmpeg kurulumu gerektirmez.

### Öne çıkan özellikler

- PDF ve görsellerde çevrimdışı sıkıştırma (`1.000.000` bayt altı hedef)
- Çevrimdışı format dönüştürme (HEIC/HEIF dahil; PDF sayfalarını ayrı görsellere aktarma)
- Çok sayfalı destekli uygulama içi çıktı önizleme
- Sürükle-bırak, alt klasör tarama ve son çıktı klasörünü hatırlama
- Onaylı üzerine yazma veya `_myl` ekiyle ayrı klasöre kaydetme
- 10 renk teması, açık/koyu görünüm, hareketli neon çerçeve, pencere opaklığı (%25–%100) ve 30 arayüz dili

### Ekran görüntüleri (Türkçe)

| Dosya sıkıştırma (koyu tema) | Format dönüştürme ve HEIC |
| --- | --- |
| ![MYL AI Compressor Türkçe dosya sıkıştırma koyu tema](docs/assets/tr/compression-dark.webp) | ![MYL AI Compressor Türkçe format dönüştürme ve HEIC](docs/assets/tr/conversion-dark.webp) |
| **Açık tema** | **Çok sayfalı PDF önizleme** |
| ![MYL AI Compressor Türkçe dosya sıkıştırma açık tema](docs/assets/tr/compression-light.webp) | ![MYL AI Compressor Türkçe uygulama içi PDF önizleme](docs/assets/tr/preview-dark.webp) |

**Ayarlar, 10 renk teması ve 30 dil**

![MYL AI Compressor Türkçe ayarlar ve temalar](docs/assets/tr/settings-dark.webp)

### Kullanım

1. **Dosya ekle** ile bir veya birden çok dosya seçin. **Klasör ekle** ile alt klasörler de taranır. Dosya ve klasörleri uygulamaya sürükleyip bırakabilirsiniz.
2. Analiz girişleri sırayla kontrol eder. Tablodaki `≈` değerleri hedef boyuttur. **Sıkıştırmaya başla** düğmesinden sonra ölçülmüş çıktı boyutu görünür. **Format dönüştürme** modunda çıktı türünü seçip **Dönüştür** düğmesine basın. Dönüştürme **Küçültme yok** ayarıyla başlar. İsteğe bağlı olarak küçültme çubuğundan **1 MB sınırı** veya bir yüzde seçin. Yüzde, dönüştürülen dosyanın boyutuna uygulanır. PDF sayfaları ayrı görseller olarak kaydedilir.
3. Bir satırı seçip **Önizlemeyi aç** ile deneme çıktısını uygulama içinde inceleyin. Çok sayfalı çıktılarda sayfalar arasında geçebilirsiniz. Özellikle **İleri PDF** satırlarında küçük yazıları ve barkodları kontrol edin.
4. Kaydedilecek dosyaları tablonun solundaki kutularda işaretleyin. **Klasöre kopyala** seçeneğiyle çıktılara `_myl` eklenir ve alt klasör yapısı korunur. Uygulama son çıktı klasörünü hatırlar. Klasör kullanılamıyorsa kaydetmeden önce yeni bir klasör seçin. **İlgili dosyanın üzerine yaz** seçeneğiyle onaydan sonra işaretli dosyalar özgün konumlarında değiştirilir. Aynı içerikte kalan kaynakların üzerine yazılmaz. Kaydedilen dosyanın bayt sayısı ölçülen denemeyle aynıdır.

**Ayarlar** ekranında 10 renk teması, açık/koyu görünüm, hareketli neon çerçeve ve 30 dil seçeneği bulunur. Dil, uygulama yeniden başlatılmadan değişir. İlk açılışta işletim sistemi dili kullanılır. Desteklenmeyen diller ve eksik yardımcı çeviriler İngilizceye döner. İşlem bitince bildirim görünür. Sağ alttan pencere opaklığını %25–%100 arasında ayarlayabilirsiniz.

**HEIC ve HEIF** dosyaları çevrimdışı olarak JPG, PNG, WebP ve diğer çıktı türlerine dönüştürülebilir. Listeye yalnızca bu türler eklendiğinde uygulama otomatik olarak **Format dönüştürme** moduna geçer. Karma listelerde bu modu menüden seçin.

### Dosya türleri ve kalite

- **PDF.** İlk geçiş kayıpsızdır. Gerekirse uygun gömülü tarama görselleri tekrar sıkıştırılır ve seçilebilir metin korunur. İleri seçenek açıkken, gerekirse sayfalar görsele dönüştürülür. Bu yöntemde sayfadaki metin seçimi, arama, yer imleri ve PDF erişilebilirlik yapısı kaybolabilir. Dijital imzalı ve parola korumalı PDF'ler değiştirilmez. Form, açıklama veya dosya eki olan belgelerde sayfaları görsele dönüştürme devreye girmez.
- **Görsel.** JPG, JPEG, JPE, JFIF, PNG, WebP, AVIF, TIFF, BMP ve GIF desteklenir. Dosya uzantısı korunur. JPEG, WebP ve AVIF'te kalite, gerekli olduğunda çözünürlük ayarlanır. Çok sayfalı TIFF'te sayfalar korunur. Animasyonlu ve çok kareli diğer görseller sınırı karşılıyorsa özgün kopya olarak kaydedilebilir. Sıkıştırılmış görsel çıktılarında EXIF gibi üstverilerin tamamı korunmayabilir.
- **Sınır.** Hedefe ulaşamayan, bozuk veya korumalı dosyaların nedeni tabloda gösterilir. Çok uzun PDF'ler ve karmaşık taramalarda okunabilirlik ayarları içinde 1 MB'a inmek mümkün olmayabilir.

### Çalıştırma

[GitHub sürümleri](https://github.com/muratveb/MYL-AI-Compressor/releases) etiketli paketleri, [GitHub Actions](https://github.com/muratveb/MYL-AI-Compressor/actions) ise derleme çıktılarını gösterir. Windows paketi x64, macOS paketleri Apple silicon ve Intel, Linux paketi x64 içindir. Paketleri arşivden çıkartın. Linux paketi bir masaüstü oturumu gerektirir. macOS paketi Apple noter onayına sahip olmayabilir.

Windows x64 için `MYL-AI-Compressor-Setup.exe` çevrimdışı ve geçerli kullanıcıya kurulur. Kurulum dili Windows arayüz dilinden seçilir. Son ekranda masaüstü kısayolu oluşturma ve uygulamayı açma seçenekleri vardır. Kaynak koddan çalışmak için Python 3.14 gerekir. Linux'ta Qt, EGL, OpenGL ve XCB kitaplıklarını kullanır.

Intel macOS'ta pikepdf kaynak koddan derlenir. Homebrew ile qpdf kurun, ardından kurulum komutundan önce `export CMAKE_PREFIX_PATH="$(brew --prefix qpdf)"`, `export CXXFLAGS="-I$CMAKE_PREFIX_PATH/include"` ve `export LDFLAGS="-L$CMAKE_PREFIX_PATH/lib"` çalıştırın.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
# macOS ve Linux
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

Geliştirme ve yerel paketleme için aynı ortamda `requirements-build.txt` bağımlılıklarını yükleyin, `python -m unittest discover -s tests -v` ile test edin ve `python package_app.py` çalıştırın. PyInstaller paketleri hedef işletim sisteminde üretilir.

### Hakkında

**© 2026 Murat Yalçın - www.muratyalcin.com.tr.** Tüm hakları saklıdır.

[Ekran görüntülü tanıtım](https://muratveb.github.io/MYL-AI-Compressor/) · [Mağaza paketleme](STORE.md) · [Değişiklik günlüğü](CHANGELOG.md) · [Gizlilik politikası](https://muratveb.github.io/MYL-AI-Compressor/privacy.html) · [Telif](LICENSE.md) · [Üçüncü taraf lisansları](THIRD_PARTY.md)

---

## English

**MYL AI Compressor** compresses and converts PDF, image, audio and video files completely offline on your computer. Your documents, temporary previews, and outputs stay on your device. The app contains no ads, analytics, account sign-in, or telemetry. PDF and image compression targets **under 1,000,000 bytes**.

**Windows x64 · GitHub** — Users of Build 20 need to install the new Setup.exe manually once. After that, the app checks GitHub for Windows releases five seconds after launch. GitHub sees the IP address and app version. Files are not sent. Use About → Check for updates → Update app to download the installer. The app checks the size and SHA-256 from GitHub. Save your work, confirm closing the app and follow the setup wizard. Microsoft Store installations use Store updates.

**Apple Silicon test build** — The standalone build requests the latest stable release from GitHub five seconds after startup. GitHub receives the IP address and app version. No user files are sent. Choose **About → Check for updates → Update app** to fetch the archive. The app checks the GitHub SHA-256 digest and bundle signature integrity, retaining the previous installation in a hidden backup alongside the app. Outside Applications it installs into `~/Applications` only if the target does not exist. Quit and open the installed copy to use the update.

In the clip editor, 0% shows the full edit and 100% provides millisecond zoom. Pan with the horizontal scrollbar or use Shift + arrow keys on the timeline to move 1 ms. Video preview is limited by the source frame rate.

### Four workspaces

- **Compression** — Reduce PDFs, images, audio and video. Automatic media compression targets a 30% reduction. Media is saved as a smaller copy and may lose resolution or sample rate. Only the first video and audio tracks are included.
- **Format conversion** — Convert images and documents. Export PDF text to Word (.docx) or Excel (.xlsx), one sheet per page. Scans without text are embedded as pictures without OCR. Complex layouts and columns may change. Conversion defaults to no size target.
- **Video & Audio** — Add MP4, MOV, MKV, WebM, M4V, 3GP, AVI or audio files (MP3, M4A, AAC, WAV, FLAC, OGG, Opus). Convert the first video track and optional first audio track to MP4, MOV, MKV or WebM. Subtitles and additional tracks are not copied. Export the first audio track as MP3, M4A (AAC), WAV or FLAC. MP3 and AAC support 128–320 kbps. Multichannel audio is mixed down to stereo. Input support depends on the codec.
- **Video editing** — Select a row and open **Edit clip**. Click the timeline, split with the blade, select a segment and press Delete. Preview skips discarded intervals. Undo with ⌘Z/Ctrl+Z. Left/right steps by 10 ms or 1 ms with Shift, up/down selects segments. Mark start and end during playback or enter seconds. Use **Keep selection** to trim or **Delete selection** to remove one or more intervals on the edited timeline. Click **Apply**, reorder with the arrows, then **Create MP4**. Checked clips become a single H.264 file matching the first clip’s aspect ratio, up to 1920 pixels on the long side. The first audio track is encoded as AAC, with silence for clips without audio.

Double-click a segment and drag it to the insertion line. Use **Audio boost** to audition 0 to +12 dB, then **Apply** to update the whole edit. Playback volume is independent of export gain. **Audio quality** sets the output AAC bitrate (128–320 kbps, default 192 kbps). Increasing the bitrate cannot restore missing detail.

Each workspace keeps its own queue and last output folder. New workspaces inherit the previously selected folder.

Double-click a file to preview it. After conversion, switch between the original file and converted output in the player. Copy mode saves automatically to the selected folder. If there is no saved folder, choose one before processing. Use **Open output folder** to see the files. Overwriting originals still requires confirmation. Each tab keeps its queue and results for the session. Works offline without a separate FFmpeg installation.

### Key features

- Offline PDF and image compression under `1,000,000` bytes
- Offline format conversion including HEIC/HEIF and PDF page export
- Built-in preview with multi-page navigation
- Drag and drop, recursive folder scanning, and remembered output folder
- Save copies with `_myl` suffix or overwrite originals with confirmation
- 10 color themes, light/dark modes, animated neon border, 25–100% window opacity, and 30 interface languages

### Screenshots (English)

| File compression (dark mode) | Format conversion & HEIC |
| --- | --- |
| ![MYL AI Compressor English file compression dark mode](docs/assets/en/compression-dark.webp) | ![MYL AI Compressor English format conversion and HEIC](docs/assets/en/conversion-dark.webp) |
| **Light mode** | **Multi-page PDF preview** |
| ![MYL AI Compressor English file compression light mode](docs/assets/en/compression-light.webp) | ![MYL AI Compressor English built-in PDF output preview](docs/assets/en/preview-dark.webp) |

**Settings, 10 color themes, and 30 languages**

![MYL AI Compressor English settings and themes](docs/assets/en/settings-dark.webp)

### How to use

1. Click **Add files** to pick one or more documents, or **Add folder** to scan subfolders recursively. You can also drag and drop files and folders directly into the window.
2. Analysis inspects inputs sequentially with a lightweight header read. **Start compression** computes exact output sizes. In **Format conversion** mode, conversion starts at **No reduction** by default, with optional **1 MB limit** or percentage controls. PDF pages are exported as individual images.
3. Select any row and click **Open preview** to inspect the prepared output inside the app, including multi-page navigation for PDFs and multi-page TIFFs.
4. Check the rows you want to save. **Copy to folder** saves copies with the `_myl` suffix while preserving subfolder structure and remembers your last output folder. **Overwrite source file** replaces confirmed originals in place without overwriting unchanged files.

Open **Settings** to pick among 10 color themes, follow-system / light / dark mode, the animated neon border, completion chime, and 30 interface languages switched live without restarting. Adjust window opacity (25–100%) from the bottom-right slider.

**HEIC and HEIF** images are decoded offline for conversion to JPG, PNG, WebP, and other supported formats. Dropping only HEIC/HEIF files automatically switches to **Format conversion** mode.

### Supported formats & privacy

- **PDF:** Starts with a lossless pass, then recompresses embedded scan images while preserving selectable text when needed. Optional page rasterization is skipped for documents with forms, annotations, or attachments. Digitally signed and password-protected PDFs are left untouched.
- **Images:** JPG, JPEG, JPE, JFIF, PNG, WebP, AVIF, TIFF, BMP, and GIF (plus HEIC/HEIF input for conversion). Multi-page TIFF pages are preserved.
- **Privacy:** All processing, temporary previews, and preferences stay strictly local on your device. See the [Privacy Policy](https://muratveb.github.io/MYL-AI-Compressor/privacy.html).

### Download & build

Download prebuilt packages from [GitHub Releases](https://github.com/muratveb/MYL-AI-Compressor/releases) (Windows x64 offline installer `MYL-AI-Compressor-Setup.exe`, macOS Apple silicon & Intel ZIP, Linux x64 tarball) or inspect CI artifacts in [GitHub Actions](https://github.com/muratveb/MYL-AI-Compressor/actions). Running from source requires Python 3.14:

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
# macOS & Linux
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

For development and native packaging, install `requirements-build.txt`, run `python -m unittest discover -s tests -v`, and build with `python package_app.py`. See [STORE.md](STORE.md) for Mac App Store and Microsoft Store MSIX packaging details.

### About

**© 2026 Murat Yalçın - www.muratyalcin.com.tr.** All rights reserved.

[Live Showcase](https://muratveb.github.io/MYL-AI-Compressor/) · [Store Packaging](STORE.md) · [Changelog](CHANGELOG.md) · [Privacy Policy](https://muratveb.github.io/MYL-AI-Compressor/privacy.html) · [License](LICENSE.md) · [Third-Party Licenses](THIRD_PARTY.md)
