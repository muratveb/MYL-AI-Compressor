# Mağaza gönderimi

## Mac App Store

Mevcut paket kimliği `tr.com.muratyalcin.myl-ai-compressor` ve macOS tabanı 15.0. Apple Developer hesabında aynı kimliğe bağlı macOS uygulama kaydı ve Mac App Store dağıtım profili gerekir. Apple Distribution ve Mac Installer Distribution kimliklerinin özel anahtarları derlemeyi yapan Mac’in Keychain’inde bulunmalıdır. Bu anahtarları veya profil dosyalarını GitHub kaynak ağacına eklemeyin.

```sh
python package_app.py \
  --mac-distribution 'Apple Distribution: TEAM NAME (TEAMID)' \
  --mac-installer-identity '3rd Party Mac Developer Installer: TEAM NAME (TEAMID)' \
  --mac-profile /path/to/mac-store.provisionprofile \
  --mac-build-number 1
```

Komut eşleşen App Sandbox yetkilerini ve profilini içeren ve `productbuild` ile imzalanan `dist/MYL-AI-Compressor-Mac-App-Store.pkg` dosyasını oluşturur. Bu paket Transporter ile etkin Apple hesabından App Store Connect'e yüklenebilir. Gerçek macOS ekran görüntüleri, yaş derecelendirmesi, dağıtım bölgeleri, uygulama erişim notları ve üçüncü taraf lisansları gönderim öncesinde gözden geçirilmelidir.

GitHub’dan doğrudan dağıtılan ZIP paketi ayrı bir kanaldır. Apple’ın güvenilir doğrudan dağıtımı için Developer ID imzası ve noter onayı gerekir. [Apple dağıtım kılavuzu](https://developer.apple.com/macos/distribution/)

## Microsoft Store

Partner Center üzerinden **Apps and games → New product → MSIX or PWA app** adımıyla uygulama adını ayırın. **Product management → Product identity** sayfasındaki şu değerleri bire bir kullanın:

- `Package/Identity/Name`
- `Package/Identity/Publisher` (örn. `CN=XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX`)
- `Publisher display name`
- Ayırdığınız `Display name` (varsayılan: `MYL AI Compressor`)

Microsoft Store MSIX paketlerinde ilk sürüm bileşeni (`Major`) en az `1`, dördüncü bileşen (`Revision`) ise `0` olmalıdır (örneğin `1.0.0.0`). Bu nedenle uygulama sürümü `1.0.0` olarak ayarlanmıştır. [`tools/build_msix.py`](tools/build_msix.py) `makeappx.exe` aracını `PATH` ve Windows Kits SDK klasörlerinde otomatik arar ve değerleri paketlemeden önce doğrular.

### Seçenek 1: GitHub Actions ile MSIX üretmek (önerilen)

GitHub deposunda **Settings → Secrets and variables → Actions → Variables** altında şu değişkenleri tanımlayın (isteğe bağlı olarak doğrudan iş akışı çalıştırırken de girebilirsiniz):

- `MS_STORE_IDENTITY_NAME`
- `MS_STORE_PUBLISHER`
- `MS_STORE_PUBLISHER_DISPLAY_NAME`
- `MS_STORE_DISPLAY_NAME` (isteğe bağlı; boşsa `MYL AI Compressor`)

Ardından **Actions → Microsoft Store MSIX → Run workflow** ile `MYL-AI-Compressor.msix` dosyasını üretip **Artifacts → microsoft-store-msix** altından indirin. Aynı değişkenler tanımlandığında `Desktop builds` iş akışı da `windows-x64-msix` artifact'ını üretir. İmzasız Store MSIX dosyası herkese açık GitHub sürümüne eklenmez.

### Seçenek 2: Windows bilgisayarda yerel olarak derlemek

Python 3.14 ve Windows 10/11 SDK kurulu bir Windows makinede PowerShell üzerinden:

```powershell
.\tools\build_windows_store.ps1 `
  -Identity 'PARTNER-CENTER-NAME' `
  -Publisher 'CN=PARTNER-CENTER-PUBLISHER' `
  -PublisherDisplayName 'PUBLISHER DISPLAY NAME' `
  -DisplayName 'MYL AI Compressor'
```

Doğrudan paketleme komutu:

```powershell
python package_app.py
python tools/build_msix.py --source 'dist/MYL AI Compressor' --output 'dist/MYL-AI-Compressor.msix' --identity 'PARTNER-CENTER-NAME' --publisher 'CN=PARTNER-CENTER-PUBLISHER' --publisher-display-name 'PUBLISHER DISPLAY NAME' --overwrite
```

### İlk yükleme ve sertifikasyon

İlk gönderim Partner Center web arayüzünden yapılır. Oluşturulan imzasız `.msix` paketini yükleyin; Microsoft Store kabul edilen paketi kendi sertifikasıyla imzalar. Uygulama Qt masaüstü işlemi olarak çalıştığı için Partner Center'da `runFullTrust` özelliğini gerekçelendirin (kullanıcının seçtiği yerel PDF ve görselleri çevrimdışı sıkıştırma/dönüştürme). [Microsoft Store MSIX hazırlık listesi](https://learn.microsoft.com/windows/apps/publish/store-readiness-checklist)

Mağaza listeleri için [gizlilik politikası](https://muratveb.github.io/MYL-AI-Compressor/privacy.html) ve [destek sitesi](https://www.muratyalcin.com.tr) kullanılır.

### Sonraki sürümler için otomatik güncelleme (`msstore` CLI)

Uygulama Microsoft Store'da ilk kez yayınlandıktan sonra, Partner Center'a bağlı bir Microsoft Entra ID uygulaması (Manager rolü) oluşturup GitHub deposunda şu bilgileri tanımlarsanız **Microsoft Store MSIX** iş akışındaki `publish_to_store` seçeneğiyle güncellemeleri doğrudan gönderebilirsiniz:

- Secrets: `AZURE_AD_TENANT_ID`, `AZURE_AD_APPLICATION_CLIENT_ID`, `AZURE_AD_APPLICATION_SECRET`, `SELLER_ID`
- Variable: `MS_STORE_PRODUCT_ID`

