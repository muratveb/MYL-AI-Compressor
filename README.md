# MYL AI Compressor

MYL AI Compressor, SGK'ya yüklenmek üzere PDF ve görselleri bilgisayarınızda sıkıştıran Türkçe bir masaüstü uygulamasıdır. Kaydedilen her dosya **1.000.000 bayttan küçüktür**. Belgeler, geçici önizlemeler ve çıktı dosyaları bilgisayarınızda kalır.

## Kullanım

1. **Dosya ekle** ile bir veya birden çok dosya seçin. **Klasör ekle** ile alt klasörler de taranır. Sürükle-bırak desteği etkinse dosya ve klasörleri uygulamaya bırakabilirsiniz.
2. **Hedef küçültme** kaydırıcısını ayarlayın. **%0 · Otomatik** boyut sınırını hedefler. Örneğin %40, 800 KB'lık bir dosya için en çok 480 KB'lık çıktı ister. Her denemeden sonra tabloda gerçek deneme boyutu ve küçülme yüzdesi görünür. Hedef yüzdesi aşılsa bile 1 MB altındaki en küçük uygun deneme saklanabilir. Kaydırıcı hareketinden sonra yeni ölçümler arka planda hazırlanır.
3. Bir satırı seçip **Önizlemeyi aç** ile deneme çıktısını inceleyin. Özellikle **İleri PDF** satırlarında küçük yazıları ve barkodları kontrol edin.
4. **Çıktıları kaydet** düğmesine basın ve hedef klasörü seçin. Kaydedilen dosyanın bayt sayısı ölçülen denemeyle aynıdır. Çıktılara `_myl` eklenir ve ad çakışmalarında yeni ad kullanılır. Klasör taramasında alt klasör yapısı korunur.

Sağ üstteki anahtarlar açık/koyu temayı ve tamamlanma zilini yönetir. Program açılırken sistem teması okunur. Algılanamayan temalarda açık görünüm kullanılır. Kaydetme sonunda sonuç bildirimi görünür. Zil etkinse iki tonlu ses çalar.

## Dosya türleri ve kalite

- **PDF.** İlk geçiş kayıpsızdır. Gerekirse uygun gömülü tarama görselleri tekrar sıkıştırılır ve seçilebilir metin korunur. İleri seçenek açıkken, gerekirse sayfalar görsele dönüştürülür. Bu yöntemde sayfadaki metin seçimi, arama, yer imleri ve PDF erişilebilirlik yapısı kaybolabilir. Dijital imzalı ve parola korumalı PDF'ler değiştirilmez. Form, açıklama veya dosya eki olan belgelerde sayfaları görsele dönüştürme devreye girmez.
- **Görsel.** JPG, JPEG, JPE, JFIF, PNG, WebP, AVIF, TIFF, BMP ve GIF desteklenir. Dosya uzantısı korunur. JPEG, WebP ve AVIF'te kalite, gerekli olduğunda çözünürlük ayarlanır. Çok sayfalı TIFF'te sayfalar korunur. Animasyonlu ve çok kareli diğer görseller sınırı karşılıyorsa özgün kopya olarak kaydedilebilir. Sıkıştırılmış görsel çıktılarında EXIF gibi üstverilerin tamamı korunmayabilir.
- **Sınır.** Hedefe ulaşamayan, bozuk veya korumalı dosyaların nedeni tabloda gösterilir. Çok uzun PDF'ler ve karmaşık taramalarda okunabilirlik ayarları içinde 1 MB'a inmek mümkün olmayabilir. SGK'nın kabul ettiği dosya türleri kullanılmalıdır.

## Çalıştırma

[GitHub sürümleri](https://github.com/muratveb/MYL-AI-Compressor/releases) etiketli paketleri, [GitHub Actions](https://github.com/muratveb/MYL-AI-Compressor/actions) ise derleme çıktılarını gösterir. Windows paketi x64, macOS paketleri Apple silicon ve Intel, Linux paketi x64 içindir. Paketleri arşivden çıkartın. Linux paketi bir masaüstü oturumu gerektirir. macOS paketi Apple noter onayına sahip olmayabilir.

Kaynak koddan çalıştırmak için Python 3.14 ve Tk gereklidir. Windows ve macOS'ta Tk içeren Python, Linux'ta dağıtımın Tk bileşeni kullanılabilir.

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

[Değişiklik günlüğü](CHANGELOG.md) · [Telif](LICENSE.md) · [Üçüncü taraf lisansları](THIRD_PARTY.md)
