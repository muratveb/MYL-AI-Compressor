# Değişiklik günlüğü

Saatler ISO 8601 biçiminde ve bilgisayarın yerel saat diliminde kaydedilir.

## Geliştirme sürümü

## 1.0.1 · Windows x64

- **2026-12-29T09:51:14+03:00** — Windows GitHub kurulumuna gecikmeli sürüm denetimi, bildirim, Hakkında ekranında elle denetim ve onaylı güncelleme eklendi. Kurucu boyut ve SHA-256 doğrulamasından sonra uygulamanın kapanmasını bekler. Microsoft Store paketleri bu denetime katılmaz.

## 1.0.1 (22) · Apple Silicon

- **2026-12-28T22:40:02+03:00** — GitHub güncelleme testi için 1.0.0 (21) sürümünden yalnızca sürüm numarası değiştirildi.

## 1.0.0 (21) · Apple Silicon

- **2026-12-28T22:31:05+03:00** — Hakkında bölümüne web sitesinin yanına doğrudan proje deposunu açan GitHub kısayolu eklendi.

- **2026-12-28T22:29:10+03:00** — Hakkında ekranında güncelleme denetimi ile kurulumu ayrı, simgeli düğmelere taşıdık. Programı güncelle yalnızca yeni sürüm bulunduğunda görünür.

- **2026-12-28T22:25:24+03:00** — Apple Silicon için bağımsız test sürümü, açılıştan sonra GitHub Releases güncellemelerini arka planda denetler. Hakkında ekranından kullanıcı onayıyla indirme ve kurulum eklenmiştir. App Store sürümü kapsam dışıdır.
- **2026-12-28T22:25:04+03:00** — Klip düzenleyici önizlemesi ve zaman çizelgesi pencereye uyum sağlar. %0–100 yakınlaştırma, yatay kaydırma ve milisaniyeli cetvel eklendi.


- **2026-12-28T22:00:10+03:00** — Linux derlemelerine Qt Multimedia için gereken VA-API ve ses kitaplıkları eklendi.
- **2026-12-28T21:49:36+03:00** — Word şablonunun MSIX ile çakışan açılmış kopyası paket dışında bırakıldı. Kullanılan DOCX ve XML şablonları korundu.

- **2026-12-28T21:35:11+03:00** — Klip düzenleyicide parçalar çift tıklama ve sürükleme ile sıralanabilir. Önizleme ve MP4 çıktısı yeni sırayı izler. Sıralama geri alınabilir.
- **2026-12-28T21:35:12+03:00** — Ses yükseltme (0 ile +12 dB), yüksek seslerde tepe sınırlama, canlı önizleme ve AAC bit hızı seçimi (128–320 kbps) eklendi. Ses önizlemesi kapanırken oluşan Qt hatası giderildi. Yeni denetimler 30 dilde sunulur.

- **2026-12-28T21:26:17+03:00** — Klip düzenleyiciye bölme, parça seçme, silme ve geri alma simgeleri eklendi. Kalan parçalar boşluksuz zaman çizelgesinde önizlenir. Milisaniye alanları, klavye kısayolları ve 30 dil desteklenir.

- **2026-12-28T21:14:18+03:00** — Sekme başına çıktı dizini, macOS klasör izni ve geçici çalışma alanı ayrıldı. Dosya kimliği ve içerik değişikliği kontrolleri, Finder üst verisi kaynaklı gereksiz uyarıları önleyecek şekilde güncellendi.
- **2026-12-28T21:18:12+03:00** — Çevrimdışı video düzenleme sekmesine kırpma, birden fazla bölüm silme, klip sıralama, tek MP4 oluşturma, ses eşleme, önizleme ve 30 dilde kontroller eklendi.

- **2026-12-28T21:03:25+03:00** — İlk sekmede PDF, görsel, ses ve video sıkıştırma birleştirildi. Ses ve video özgün dosyaları korunur. Otomatik medya hedefi %30 küçültmedir.
- **2026-12-28T21:03:26+03:00** — Fotoğraf ve belge dönüşümü ayrı sekmeye taşındı. Word ve Excel çıktıları, tarama görselleri, uygulama içi içerik önizlemesi ve 30 dil için yeni metinler eklendi.

- **2026-12-28T20:52:43+03:00** — Dönüştür düğmesi seçili klasöre tek adımda kaydeder. Kayıtlı klasör yoksa önce klasör seçilir. Ayrı kaydetme düğmesi kaldırıldı ve yerine Çıktı klasörünü aç düğmesi yerleştirildi.

- **2026-12-28T20:50:29+03:00** — Klasöre kopyalama modunda hazırlanan dosyalar seçili çıktı klasörüne otomatik kaydedilir. Başarı bildirimi kayıt sonrası bilgi düğmesinin altında gösterilir. Yazılamayan çıktılar tekrar denenebilir.

- **2026-12-28T20:46:37+03:00** — Ses ve video dönüştürme ekranına MP4, MOV, MKV ve WebM video çıktıları eklendi. Sessiz videolar ve telefonla dik çekilen videolar desteklenir. Başlık ve açıklamalar 30 dilde güncellendi.

- **2026-12-28T20:35:00+03:00** — Sıkıştırma, Fotoğraf ve Video ve Ses için ayrı dosya listeleri ve üst sekmeler eklendi. Küçük pencerelerde işlem seçenekleri kaydırılabilir.
- **2026-12-28T20:36:00+03:00** — Video ve ses dosyalarından çevrimdışı MP3, M4A, WAV ve FLAC üretimi, bit hızı seçimi ve işlem iptali eklendi.
- **2026-12-28T20:41:00+03:00** — Uygulama içi video ve ses oynatıcı, dönüşüm öncesi belge ve fotoğraf önizlemesi, temaya uyumlu üst görseller ve 30 dil için medya metinleri eklendi.

## 1.0.0

- **2026-12-24T09:22:25+03:00** — Microsoft Store MSIX sürüm gereksinimi (`Major >= 1`, `Revision = 0`) için uygulama sürümü `1.0.0`'a yükseltildi ve NSIS varsayılan sürümü eşitlendi.
- **2026-12-24T09:22:25+03:00** — `tools/build_msix.py` doğrudan çalıştırmada görülen modül içe aktarma hatası giderildi; Windows SDK `makeappx.exe` otomatik bulma, kimlik/yayıncı/sürüm doğrulamaları, `--display-name` ve `--overwrite` desteği ile RGBA simge dönüştürme eklendi.
- **2026-12-24T09:22:25+03:00** — MSIX paketleme aracı için birim testleri, Windows CI akışında gerçek `makeappx.exe` doğrulaması, isteğe bağlı `Microsoft Store MSIX` GitHub Actions iş akışı, `tools/build_windows_store.ps1` yardımcı betiği ve güncellenmiş `STORE.md` rehberi eklendi.
- **2026-12-24T11:06:18+03:00** — `README.md` ve GitHub Pages tanıtım sayfası (`docs/index.html`, `docs/screen.css`), sentetik `1440×900` Türkçe ve İngilizce WebP ekran görüntüleri (`docs/assets/tr/`, `docs/assets/en/`) ile çift dilli açıklamalar ve özellik listeleriyle güncellendi.

## 0.3.4

- **2026-12-23T09:01:00+03:00** — Format dönüştürme varsayılan olarak küçültmesiz çalışır. 1 MB sınırı ve yüzdeyle küçültme çubuktan seçilebilir.
- **2026-12-23T09:01:00+03:00** — iPhone HEIC fotoğraflarının JPEG olarak tam çözünürlükte kaydedilmesi doğrulandı. Destekleyen çıktı formatlarında renk profili korunur.
- **2026-12-23T09:01:00+03:00** — Son çıktı klasörü yeniden açılışta yüklenir. Klasör kullanılamadığında uygulama uyarı gösterir ve kaydetmeden önce yeni bir klasör ister. Mac App Store paketi klasör iznini güvenlik kapsamlı yer imiyle saklar.
- **2026-12-23T09:03:00+03:00** — macOS paketlemesi, imzalamadan önce derleme kopyasının dosya özniteliklerini temizler ve gömülü çerçeveleri uygulamadan önce imzalar.

## 0.3.3

- **2026-12-23T08:45:00+03:00** — macOS paketine gerçek sürüm ve macOS 15 taban bilgisi eklendi. Apple paketleme akışı kod imzası doğrulaması, Mac App Store profili ve imzalı yükleyici desteği aldı. Sandbox altında yerel dosya seçici ve macOS Image I/O ile HEIC çözme eklendi.
- **2026-12-23T08:46:00+03:00** — Microsoft Partner Center kimliğiyle MSIX oluşturma aracı, mağaza gönderim belgeleri ve uygulama gizlilik politikası eklendi.

## 0.3.2

- **2026-12-23T08:26:00+03:00** — Başlat ve Çıktıları kaydet düğmeleri arasına boşluk eklendi. Alt satırdaki sürüm ve hak bildirimi kaldırıldı. Yıl, geliştirici ve web bağlantısı mevcut tema renkleriyle korundu.
- **2026-12-23T08:27:11+03:00** — Opaklık aralığı %25–%100 olarak sınırlandı. HEIC ve HEIF görselleri için çevrimdışı giriş desteği ve bağımsız yerel kod çözücü eklendi. HEIC → JPG ve PNG akışları kaynak dosya korunarak doğrulandı.

## 0.3.1

- **2026-12-22T22:23:00+03:00** — Alt telif satırı sürüm, geliştirici ve tema renkli web bağlantısı bölümlerine ayrıldı. İşlem ve format seçicileri ile seçili dosya satırlarının açık tema kontrastı iyileştirildi.
- **2026-12-22T22:24:00+03:00** — Pencere kenarına Ayarlar'dan yönetilen hareketli neon renk döngüsü eklendi. Dil seçimi artık görünür ayarları, durum metinlerini ve bildirimleri yeniden başlatmadan güncelliyor.
- **2026-12-22T22:25:00+03:00** — Windows kurulumunun son ekranına masaüstü kısayolu ve uygulamayı çalıştır seçenekleri eklendi. Kısayol seçilirse kaldırıcı bu kısayolu da yönetir.
- **2026-12-23T08:15:00+03:00** — Dil değişiminde pencere opaklığı göstergesinin mevcut değeri koruduğu doğrulandı.

## 0.3.0

- **2026-12-22T21:55:00+03:00** — Dosya başlığı ve boyutuyla çalışan sırayla analiz, kullanıcı tarafından başlatılan sıkıştırma ve bağımsız işlem tamamlandı bildirimi eklendi.
- **2026-12-22T21:59:00+03:00** — Çevrimdışı PDF/görsel dönüşümü, sayfa bazında çıktı, pencere opaklığı ve bağlantılı telif satırı eklendi. İlk açılışta sistem dilini izleyen 30 arayüz dili ve Windows kurulum sihirbazı eklendi.
- **2026-12-22T22:05:00+03:00** — Sentetik belgelerle ekran görüntülü tanıtım sayfası hazırlandı. Başarılı ana dal Windows derlemelerinin kurulum dosyasıyla ve değişiklik notlarıyla otomatik GitHub sürümü oluşturması yapılandırıldı. Linux ve macOS paketleri başarıyla derlendiklerinde aynı sürüme eklenir.

## 0.2.0

- **2026-12-22T21:24:40+03:00** — Arayüz Qt ile yeniden tasarlandı. Çerçevesiz ana pencere, özel başlık çubuğu, dosya seçici, Ayarlar, Hakkında ve bildirim arayüzü eklendi. Hakkında ekranındaki SGK metni kaldırıldı.
- **2026-12-22T21:26:13+03:00** — Açık ve koyu modu bulunan 10 renk teması, sistem görünümüne uyma ve kalıcı tema/zil tercihleri eklendi. İşaretli dosyalar için onaylı ve atomik üzerine yazma ile dosya bazında kaydetme seçimi eklendi.
- **2026-12-22T21:28:00+03:00** — Özel dosya seçicinin etiketleri Türkçeleştirildi. Tema seçenekleri, farklı klasöre kaydetme, işaretli dosyanın üzerine yazma ve onaydan vazgeçme Windows'ta doğrulandı.
- **2026-12-22T21:30:00+03:00** — Görsel ve PDF önizlemeleri temalı uygulama penceresine taşındı. Çok sayfalı çıktılara sayfa geçişi eklendi.
- **2026-12-22T21:32:26+03:00** — Taşınabilir Windows paketi, dosya seçici ve PDF önizlemesiyle doğrulandı. Windows masaüstü kısayolu oluşturuldu. Linux derleme ortamına Qt için EGL ve ilgili görüntü kitaplıkları eklendi.

## 0.1.1

- **2026-12-22T21:04:00+03:00** — WebP kodlayıcısına iletilen yöntem parametresinin ad çakışması giderildi ve tekrarını önleyen test eklendi. AVIF, WebP, GIF, BMP, JPE ve JFIF için ek Windows sıkıştırma kontrolleri yapıldı.

## 0.1.0

- **2026-12-22T20:44:00+03:00** — Proje adı MYL AI Compressor olarak belirlendi ve herkese açık GitHub deposu açıldı. Murat Yalçın telif bildirimi ve proje web sitesi eklendi.
- **2026-12-22T20:47:00+03:00** — PDF ve görseller için kayıpsız geçişler, kademeli sıkıştırma, ölçülen önizlemeler, dosya türü doğrulaması ve 999.999 bayt çıktı sınırı eklendi.
- **2026-12-22T20:50:00+03:00** — Tekli ve toplu dosya seçimi, alt klasör taraması, sürükle-bırak, yüzde kaydırıcısı, çıktı önizlemesi ve tablolu Türkçe arayüz eklendi. Açık ve koyu tema, sistem teması algılama, işlem bildirimi ve zil anahtarı eklendi.
- **2026-12-22T20:55:00+03:00** — Windows'ta dokuz motor testi ve masaüstü akış testi çalıştırıldı. Yüksek kaliteli JPEG kodlamasında görülen yazma hatası giderildi. Windows, macOS ve Linux için test, paketleme ve etiketli sürüm yayımlama iş akışı eklendi.
- **2026-12-22T21:00:00+03:00** — Özel uygulama simgesi ve fare, sürükleme ve klavye ile çalışabilen görsel hedef kaydırıcısı eklendi. Telif ve web sitesi GitHub depo bilgilerinde yayımlandı. CI'da Windows geçici yol eşleştirmesi ve Intel macOS PDF derleme bağımlılıkları düzeltildi.
- **2026-12-22T21:01:09+03:00** — Windows x64 taşınabilir paketinde %80 hedefiyle klasör işleme ve sonuç bildirimi doğrulandı. Sentetik PDF, JPG ve PNG çıktıları sırasıyla 179.610, 381.645 ve 670.993 bayt olarak kaydedildi. Windows ve Linux x64 CI paketleri başarıyla oluşturuldu.
