# MYL AI Compressor

MYL AI Compressor, PDF ve görselleri bilgisayarınızda sıkıştıran ve dönüştüren Türkçe bir masaüstü uygulamasıdır. Sıkıştırma çıktıları **1.000.000 bayttan küçüktür**. Belgeler, geçici önizlemeler ve çıktı dosyaları bilgisayarınızda kalır.

## Kullanım

1. **Dosya ekle** ile bir veya birden çok dosya seçin. **Klasör ekle** ile alt klasörler de taranır. Dosya ve klasörleri uygulamaya sürükleyip bırakabilirsiniz.
2. Analiz girişleri sırayla kontrol eder. Tablodaki `≤` değerleri hedef boyuttur. **Sıkıştırmaya başla** düğmesinden sonra ölçülmüş çıktı boyutu görünür. **Format dönüştürme** modunda çıktı türünü seçip **Dönüştürmeye başla**'ya basın. Dönüştürme **Küçültme yok** ayarıyla başlar. İsteğe bağlı olarak küçültme çubuğundan **1 MB sınırı** veya bir yüzde seçin. Yüzde, dönüştürülen dosyanın boyutuna uygulanır. PDF sayfaları ayrı görseller olarak kaydedilir.
3. Bir satırı seçip **Önizlemeyi aç** ile deneme çıktısını uygulama içinde inceleyin. Çok sayfalı çıktılarda sayfalar arasında geçebilirsiniz. Özellikle **İleri PDF** satırlarında küçük yazıları ve barkodları kontrol edin.
4. Kaydedilecek dosyaları tablonun solundaki kutularda işaretleyin. **Klasöre kopyala** seçeneğiyle çıktılara `_myl` eklenir ve alt klasör yapısı korunur. Uygulama son çıktı klasörünü hatırlar. Klasör kullanılamıyorsa kaydetmeden önce yeni bir klasör seçin. **İlgili dosyanın üzerine yaz** seçeneğiyle onaydan sonra işaretli dosyalar özgün konumlarında değiştirilir. Aynı içerikte kalan kaynakların üzerine yazılmaz. Kaydedilen dosyanın bayt sayısı ölçülen denemeyle aynıdır.

**Ayarlar** ekranında 10 renk teması, açık/koyu görünüm, hareketli neon çerçeve ve 30 dil seçeneği bulunur. Dil, uygulama yeniden başlatılmadan değişir. İlk açılışta işletim sistemi dili kullanılır. Desteklenmeyen diller ve eksik yardımcı çeviriler İngilizceye döner. İşlem bitince bildirim görünür. Sağ alttan pencere opaklığını %25–%100 arasında ayarlayabilirsiniz.

**HEIC ve HEIF** dosyaları çevrimdışı olarak JPG, PNG, WebP ve diğer çıktı türlerine dönüştürülebilir. Listeye yalnızca bu türler eklendiğinde uygulama otomatik olarak **Format dönüştürme** moduna geçer. Karma listelerde bu modu menüden seçin.

## Dosya türleri ve kalite

- **PDF.** İlk geçiş kayıpsızdır. Gerekirse uygun gömülü tarama görselleri tekrar sıkıştırılır ve seçilebilir metin korunur. İleri seçenek açıkken, gerekirse sayfalar görsele dönüştürülür. Bu yöntemde sayfadaki metin seçimi, arama, yer imleri ve PDF erişilebilirlik yapısı kaybolabilir. Dijital imzalı ve parola korumalı PDF'ler değiştirilmez. Form, açıklama veya dosya eki olan belgelerde sayfaları görsele dönüştürme devreye girmez.
- **Görsel.** JPG, JPEG, JPE, JFIF, PNG, WebP, AVIF, TIFF, BMP ve GIF desteklenir. Dosya uzantısı korunur. JPEG, WebP ve AVIF'te kalite, gerekli olduğunda çözünürlük ayarlanır. Çok sayfalı TIFF'te sayfalar korunur. Animasyonlu ve çok kareli diğer görseller sınırı karşılıyorsa özgün kopya olarak kaydedilebilir. Sıkıştırılmış görsel çıktılarında EXIF gibi üstverilerin tamamı korunmayabilir.
- **Sınır.** Hedefe ulaşamayan, bozuk veya korumalı dosyaların nedeni tabloda gösterilir. Çok uzun PDF'ler ve karmaşık taramalarda okunabilirlik ayarları içinde 1 MB'a inmek mümkün olmayabilir. SGK'nın kabul ettiği dosya türleri kullanılmalıdır.

## Çalıştırma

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

## Hakkında

**© 2026 Murat Yalçın - www.muratyalcin.com.tr.** Tüm hakları saklıdır.

[Ekran görüntülü tanıtım](https://muratveb.github.io/MYL-AI-Compressor/) · [Mağaza paketleme](STORE.md) · [Değişiklik günlüğü](CHANGELOG.md) · [Telif](LICENSE.md) · [Üçüncü taraf lisansları](THIRD_PARTY.md)
